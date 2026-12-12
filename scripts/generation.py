"""Lot 4 : génération de réponses avec qwen3:1.7b (Ollama), sans RAG puis avec RAG.

Chaque question de data/questions.jsonl est posée dans une configuration :
  - sans_rag        : le modèle répond de mémoire ;
  - rag_dense_k<K>  : on lui donne les K meilleurs passages de la recherche dense (découpage symbole).
Sortie : resultats/generation.jsonl (le champ "exacte" reste vide : c'est TOI qui le juges ensuite).
Le script reprend où il s'est arrêté si on le relance.

Usage :
    python scripts/generation.py --test                 # 1 question, pour mesurer le temps
    python scripts/generation.py                        # sans_rag + rag k=5
    python scripts/generation.py --k 1                  # expérience sur le nombre de passages
    python scripts/generation.py --prompt v2            # version 2 : refus détecté dans le texte
"""
import argparse
import json
import os
import re
import time
import urllib.request

URL = "http://localhost:11434/api/chat"
MODELE = "qwen3:1.7b"
SORTIE = "resultats/generation.jsonl"
SCHEMA = {"type": "object",
          "properties": {"reponse": {"type": "string"}, "code": {"type": "string"},
                         "refus": {"type": "boolean"}},
          "required": ["reponse", "code", "refus"]}
SYS_RAG = ("Tu réponds à des questions sur la bibliothèque Python simpy, en français, uniquement à partir "
           "des sources fournies. Cite les sources utilisées entre crochets avec leur identifiant, par exemple "
           "[simpy.Resource#0]. Si les sources ne permettent pas de répondre, ou si le nom demandé n'apparaît "
           "pas dans les sources, mets refus à true et écris dans reponse que cela n'existe pas dans la "
           "documentation fournie. N'invente jamais de nom de classe, de méthode ou de paramètre. "
           "Mets dans code un court exemple Python seulement s'il est utile, sinon une chaîne vide.")
SYS_SANS = ("Tu réponds à des questions sur la bibliothèque Python simpy, en français. Si tu ne connais pas "
            "la réponse, ou si le nom demandé n'existe pas dans simpy, mets refus à true et dis que tu ne sais "
            "pas. N'invente jamais de nom de classe, de méthode ou de paramètre. Mets dans code un court "
            "exemple Python seulement s'il est utile, sinon une chaîne vide.")

# ---- version 2 : plus de case "refus" (le petit modèle la cochait à tort) ; le refus est une phrase fixe
SCHEMA_V2 = {"type": "object",
             "properties": {"reponse": {"type": "string"}, "code": {"type": "string"}},
             "required": ["reponse", "code"]}
PHRASE_RAG = "Cela n'existe pas dans la documentation fournie."
PHRASE_SANS = "Je ne sais pas."
SYS_RAG_V2 = ("Tu réponds à des questions sur la bibliothèque Python simpy, en français, en une à trois phrases, "
              "uniquement à partir des sources fournies. Chaque phrase de ta réponse se termine par "
              "l'identifiant de la source utilisée entre crochets, par exemple : La capacité par défaut est 1 "
              "[simpy.Resource#0]. Si la réponse n'est pas dans les sources, ou si le nom demandé n'apparaît "
              f"dans aucune source, réponds exactement : {PHRASE_RAG} N'invente jamais de nom. "
              "Mets dans code un court exemple Python seulement s'il est utile, sinon une chaîne vide.")
SYS_SANS_V2 = ("Tu réponds à des questions sur la bibliothèque Python simpy, en français, en une à trois phrases. "
               f"Si tu ne connais pas la réponse, ou si le nom demandé n'existe pas dans simpy, réponds exactement : "
               f"{PHRASE_SANS} N'invente jamais de nom. Mets dans code un court exemple Python seulement s'il "
               "est utile, sinon une chaîne vide.")


def est_refus(texte):
    """Refus = la réponse commence par la phrase fixe demandée (apostrophes normalisées)."""
    t = re.sub(r"\s+", " ", texte.replace("\u2019", "'")).strip().lower()
    return t.startswith(PHRASE_RAG.lower()[:-1]) or t.startswith(PHRASE_SANS.lower()[:-1])


def lire(chemin):
    return [json.loads(l) for l in open(chemin, encoding="utf-8") if l.strip()]


def demander(systeme, utilisateur, max_tokens, schema):
    corps = {"model": MODELE, "stream": False, "think": False, "format": schema,
             "messages": [{"role": "system", "content": systeme}, {"role": "user", "content": utilisateur}],
             "options": {"temperature": 0.3, "seed": 1, "num_predict": max_tokens}}
    req = urllib.request.Request(URL, data=json.dumps(corps).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.loads(r.read().decode("utf-8"))["message"]["content"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=5, help="nombre de passages donnés au modèle")
    ap.add_argument("--prompt", choices=["v1", "v2"], default="v1")
    ap.add_argument("--max-tokens", type=int, default=500)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()

    questions = lire("data/questions.jsonl")
    if a.test:
        questions = questions[:1]
    recherche = {r["qid"]: r["passages"] for r in lire("resultats/recherche.jsonl")
                 if r["config"] == "dense_symbole"}
    faits = set()
    if not a.test and os.path.exists(SORTIE):
        faits = {(r["qid"], r["config"]) for r in lire(SORTIE)}

    v2 = a.prompt == "v2"
    suffixe = "_v2" if v2 else ""
    confs = (f"sans_rag{suffixe}", f"rag_dense_k{a.k}{suffixe}")
    travail = [(q, c) for c in confs for q in questions if (q["id"], c) not in faits]
    print(f"{len(travail)} générations à faire.")
    for i, (q, config) in enumerate(travail, 1):
        if config.startswith("sans_rag"):
            fournis, systeme, prompt = [], (SYS_SANS_V2 if v2 else SYS_SANS), f"Question : {q['question']}"
        else:
            fournis = recherche[q["id"]][:a.k]
            sources = "\n\n".join(f"[{p['id']}] {p['texte']}" for p in fournis)
            systeme, prompt = (SYS_RAG_V2 if v2 else SYS_RAG), f"Sources :\n{sources}\n\nQuestion : {q['question']}"
        debut = time.time()
        brut = demander(systeme, prompt, a.max_tokens, SCHEMA_V2 if v2 else SCHEMA)
        latence = round(time.time() - debut, 1)
        try:
            obj = json.loads(brut)
            reponse, code = str(obj.get("reponse", "")), str(obj.get("code", ""))
            refus = est_refus(reponse) if v2 else bool(obj.get("refus"))
        except (json.JSONDecodeError, AttributeError):
            reponse, code, refus = brut, "", False        # sortie coupée ou invalide : on garde le brut
        ligne = {"qid": q["id"], "config": config, "reponse": reponse, "code": code,
                 "passages_fournis": [{"id": p["id"], "symbole": p["symbole"]} for p in fournis],
                 "refus": refus, "exacte": None, "latence_s": latence}
        print(f"[{i}/{len(travail)}] {config} {q['id']} ({latence} s){' refus' if refus else ''}", flush=True)
        if a.test:
            print(json.dumps(ligne, ensure_ascii=False, indent=1))
            return
        os.makedirs(os.path.dirname(SORTIE), exist_ok=True)
        with open(SORTIE, "a", encoding="utf-8") as f:
            f.write(json.dumps(ligne, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
