"""Lot 2 - Perplexite de SmolLM2-135M sur 3 categories + test vrai/invente.
Usage : python scripts/perplexite.py
Ecrit resultats/ppl.jsonl, resultats/vrai_faux.jsonl, resultats/ppl_3tokens.json
Necessite : pip install torch transformers (CPU suffit)."""
import json, os, math, urllib.request, urllib.parse

MODELE = "HuggingFaceTB/SmolLM2-135M"
TAILLE_BLOC = 1001          # 1001 tokens -> 1000 predits par bloc
NB_BLOCS = 5                # 5 x 1000 = 5000 tokens predits par categorie
ARTICLES_FR = ["Simulation informatique", "Théorie des files d'attente", "Python (langage)",
               "Apprentissage automatique", "Grand modèle de langage", "Intelligence artificielle"]

# (objet, vrai nom, faux nom plausible) ; contexte = lignes de code qui precedent
CTX = {
    "simpy": "import simpy\nenv = simpy.Environment()\nx = simpy.",
    "env": "import simpy\nenv = simpy.Environment()\nx = env.",
    "res": "import simpy\nenv = simpy.Environment()\nres = simpy.Resource(env)\nx = res.",
    "box": "import simpy\nenv = simpy.Environment()\nbox = simpy.Container(env)\nx = box.",
    "p": "import simpy\nenv = simpy.Environment()\np = env.process(f(env))\nx = p.",
}
PAIRES = [
    ("simpy","Resource","Queue"),("simpy","PriorityResource","PriorityQueue"),("simpy","Container","Tank"),
    ("simpy","Store","Buffer"),("simpy","Timeout","Delay"),
    ("env","timeout","wait"),("env","process","spawn"),("env","run","start"),("env","now","clock"),
    ("env","peek","next_time"),("env","event","new_event"),("env","any_of","first_of"),("env","all_of","wait_all"),
    ("res","request","acquire"),("res","release","free"),
    ("box","put","add"),("box","get","take"),("box","level","amount"),
    ("p","interrupt","stop"),("p","is_alive","is_running"),
]

def lire_jsonl(c):
    return [json.loads(l) for l in open(c, encoding="utf-8") if l.strip()]

def texte_docstrings():
    return "\n\n".join(d["doc"] for d in lire_jsonl("data/corpus/simpy.jsonl") if d["doc"].strip())

def texte_code():
    import simpy
    dossier = os.path.dirname(simpy.__file__)
    morceaux = []
    for racine, _, fichiers in os.walk(dossier):
        for f in sorted(fichiers):
            if f.endswith(".py"):
                morceaux.append(open(os.path.join(racine, f), encoding="utf-8").read())
    return "\n\n".join(morceaux)

def texte_francais():
    chemin = "data/texte_francais.txt"
    if os.path.exists(chemin):
        return open(chemin, encoding="utf-8").read()
    morceaux = []
    for titre in ARTICLES_FR:
        url = ("https://fr.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&format=json&titles="
               + urllib.parse.quote(titre))
        req = urllib.request.Request(url, headers={"User-Agent": "verifdoc-etudiant/1.0"})
        data = json.load(urllib.request.urlopen(req, timeout=30))
        for page in data["query"]["pages"].values():
            morceaux.append(page.get("extract", ""))
    txt = "\n\n".join(morceaux)
    open(chemin, "w", encoding="utf-8").write(txt)
    return txt

def logprobs(model, torch, ids):
    """log-probabilites des tokens 1..n-1 sachant les precedents"""
    x = torch.tensor([ids])
    with torch.no_grad():
        logits = model(x).logits[0, :-1]
    lp = torch.log_softmax(logits.float(), dim=-1)
    return lp.gather(1, x[0, 1:].unsqueeze(1)).squeeze(1)

def main():
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM
    tok = AutoTokenizer.from_pretrained(MODELE)
    model = AutoModelForCausalLM.from_pretrained(MODELE).eval()
    os.makedirs("resultats", exist_ok=True)

    textes = {"docstrings_simpy": texte_docstrings(), "code_exemple": texte_code(), "texte_francais": texte_francais()}
    lignes, trois = [], None
    for cat, t in textes.items():
        ids = tok.encode(t, add_special_tokens=False)
        besoin = TAILLE_BLOC * NB_BLOCS
        assert len(ids) >= besoin, f"{cat} : seulement {len(ids)} tokens, il en faut {besoin}"
        for b in range(NB_BLOCS):
            bloc = ids[b * TAILLE_BLOC:(b + 1) * TAILLE_BLOC]
            lp = logprobs(model, torch, bloc)
            lignes.append({"modele": "SmolLM2-135M", "categorie": cat, "nb_tokens": len(lp),
                           "somme_logprob": float(lp.sum())})
            if trois is None and cat == "docstrings_simpy" and b == 0:
                trois = [{"token": tok.decode([bloc[i + 1]]), "logprob": float(lp[i]),
                          "proba": math.exp(float(lp[i]))} for i in range(3)]
        print(cat, "->", sum(l["nb_tokens"] for l in lignes if l["categorie"] == cat), "tokens evalues")
    with open("resultats/ppl.jsonl", "w", encoding="utf-8") as f:
        for l in lignes:
            f.write(json.dumps(l) + "\n")
    json.dump(trois, open("resultats/ppl_3tokens.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # vrai ou invente ?
    sortie = []
    for obj, vrai, faux in PAIRES:
        ctx_ids = tok.encode(CTX[obj], add_special_tokens=False)
        res = {}
        for nom, mot in (("vrai", vrai), ("faux", faux)):
            ids = tok.encode(CTX[obj] + mot, add_special_tokens=False)
            k = 0
            while k < min(len(ids), len(ctx_ids)) and ids[k] == ctx_ids[k]:
                k += 1
            lp = logprobs(model, torch, ids)           # lp[i] = log P(ids[i+1] | ids[:i+1])
            res[nom] = (float(lp[k - 1:].sum()), len(ids) - k)
        sortie.append({"modele": "SmolLM2-135M", "paire": f"{obj}.{vrai} / {obj}.{faux}",
                       "logprob_vrai": res["vrai"][0], "logprob_faux": res["faux"][0],
                       "nb_tokens_vrai": res["vrai"][1], "nb_tokens_faux": res["faux"][1]})
    with open("resultats/vrai_faux.jsonl", "w", encoding="utf-8") as f:
        for s in sortie:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    gagnees = sum(s["logprob_vrai"] > s["logprob_faux"] for s in sortie)
    print("vrai > invente :", gagnees, "/", len(sortie))
    print("termine : lancer  python evaluer.py ppl resultats/ppl.jsonl resultats/vrai_faux.jsonl")

if __name__ == "__main__":
    main()
