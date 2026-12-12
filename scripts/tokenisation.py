"""Lot 2 - Tokenisation : compare les tokenizers de Qwen3 et de SmolLM2.
Usage : python scripts/tokenisation.py
Ecrit resultats/tokenisation.jsonl, resultats/decoupages.jsonl, resultats/cout_rag.jsonl"""
import json, os, statistics

MODELES = {"qwen3": "Qwen/Qwen3-0.6B", "smollm2": "HuggingFaceTB/SmolLM2-135M"}

EXEMPLES_DECOUPAGE = [
    "simpy.PriorityResource", "Environment.all_of", "is_alive", "start_delayed",
    "env.timeout(5)", "yield req | env.timeout(5)", "RuntimeError", "5 unités de temps",
]

def lire_jsonl(chemin):
    return [json.loads(l) for l in open(chemin, encoding="utf-8") if l.strip()]

def textes():
    docs = [d["doc"] for d in lire_jsonl("data/corpus/simpy.jsonl") if d["doc"].strip()]
    questions = [q["question"] for q in lire_jsonl("data/questions.jsonl")]
    code = "\n\n".join(open(f, encoding="utf-8").read() for f in ("essais_simpy.py", "solutions_reference.py") if os.path.exists(f))
    return {
        "documentation_anglais": "\n\n".join(docs),
        "questions_francais": "\n".join(questions),
        "code_python": code,
    }, docs, questions

def compter(tok, texte):
    return len(tok.encode(texte, add_special_tokens=False))

def charger(nom_hf):
    from transformers import AutoTokenizer, AutoConfig
    tok = AutoTokenizer.from_pretrained(nom_hf)
    fenetre = AutoConfig.from_pretrained(nom_hf).max_position_embeddings
    return tok, fenetre

def mesurer(tok, fenetre, nom, textes_, docs, questions):
    lignes, decoup, cout = [], [], []
    for nom_texte, t in textes_.items():
        n = compter(tok, t)
        mots, car = len(t.split()), len(t)
        lignes.append({"modele": nom, "texte": nom_texte, "nb_tokens": n, "nb_mots": mots,
                       "nb_caracteres": car, "tokens_par_mot": round(n / mots, 3),
                       "tokens_par_caractere": round(n / car, 4)})
    for ex in EXEMPLES_DECOUPAGE:
        ids = tok.encode(ex, add_special_tokens=False)
        decoup.append({"modele": nom, "exemple": ex, "nb_tokens": len(ids),
                       "morceaux": tok.convert_ids_to_tokens(ids)})
    tailles = sorted(compter(tok, d) for d in docs)
    q_moy = statistics.mean(compter(tok, q) for q in questions)
    consigne = 150  # marge pour les instructions et le format de reponse
    mediane = statistics.median(tailles)
    pire = sum(tailles[-5:])
    for cas, passages in (("5 passages mediane", 5 * mediane), ("5 plus longs passages", pire)):
        total = passages + q_moy + consigne
        cout.append({"modele": nom, "cas": cas, "tokens_passages": round(passages),
                     "tokens_prompt": round(total), "fenetre_contexte": fenetre,
                     "part_fenetre_pct": round(100 * total / fenetre, 2)})
    return lignes, decoup, cout

def main():
    textes_, docs, questions = textes()
    os.makedirs("resultats", exist_ok=True)
    toutes = {"tokenisation": [], "decoupages": [], "cout_rag": []}
    for nom, nom_hf in MODELES.items():
        tok, fenetre = charger(nom_hf)
        a, b, c = mesurer(tok, fenetre, nom, textes_, docs, questions)
        toutes["tokenisation"] += a; toutes["decoupages"] += b; toutes["cout_rag"] += c
    for cle, lignes in toutes.items():
        with open(f"resultats/{cle}.jsonl", "w", encoding="utf-8") as f:
            for l in lignes:
                f.write(json.dumps(l, ensure_ascii=False) + "\n")
    for l in toutes["tokenisation"]:
        print(l["modele"], l["texte"], "->", l["nb_tokens"], "tokens,", l["tokens_par_mot"], "tokens/mot")
    for l in toutes["cout_rag"]:
        print(l["modele"], l["cas"], "->", l["tokens_prompt"], "tokens =", l["part_fenetre_pct"], "% de", l["fenetre_contexte"])

if __name__ == "__main__":
    main()
