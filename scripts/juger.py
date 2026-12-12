"""Jugement humain de l'exactitude des réponses (champ "exacte" de resultats/generation.jsonl).

20 questions à réponse tirées au hasard (graine 42) ; pour chacune, on te montre la réponse attendue
puis les réponses des deux configurations comparées, dans un ordre mélangé et SANS le nom de la
configuration (jugement à l'aveugle). Tu tapes :
    o = exacte    n = fausse    q = quitter (ce qui est jugé est sauvegardé)
Une réponse est exacte si elle donne le fait attendu sans affirmation fausse ajoutée.
On peut relancer le script : les réponses déjà jugées sont sautées.
"""
import json
import random
import sys

FICHIER = "resultats/generation.jsonl"
CONFIGS = ("sans_rag_v2", "rag_dense_k5_v2")
NB = 20

questions = {q["id"]: q for q in map(json.loads, open("data/questions.jsonl", encoding="utf-8"))}
lignes = [json.loads(l) for l in open(FICHIER, encoding="utf-8") if l.strip()]
index = {(r["qid"], r["config"]): r for r in lignes}

repondables = sorted(q for q, v in questions.items() if v.get("preuves"))
choisies = sorted(random.Random(42).sample(repondables, NB))
hasard = random.Random(7)


def sauver():
    with open(FICHIER, "w", encoding="utf-8") as f:
        for r in lignes:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


a_faire = [(qid, c) for qid in choisies for c in CONFIGS if index[(qid, c)].get("exacte") is None]
print(f"{len(a_faire)} réponses à juger sur {NB * len(CONFIGS)}.\n")
for n, qid in enumerate(choisies, 1):
    restantes = [c for c in CONFIGS if index[(qid, c)].get("exacte") is None]
    if not restantes:
        continue
    ordre = list(restantes)
    hasard.shuffle(ordre)
    print("=" * 70)
    print(f"Question {n}/{NB} ({qid}) : {questions[qid]['question']}")
    print(f"RÉPONSE ATTENDUE : {questions[qid]['reponse_attendue']}\n")
    for k, c in enumerate(ordre, 1):
        r = index[(qid, c)]
        print(f"--- Réponse {k} ---\n{r['reponse'][:700]}")
        if r.get("code"):
            print(f"[code] {r['code'][:300]}")
        while True:
            rep = input("Exacte ? (o / n / q pour quitter) : ").strip().lower()
            if rep in ("o", "n", "q"):
                break
        if rep == "q":
            sauver()
            print("Sauvegardé. Relance le script pour continuer.")
            sys.exit(0)
        r["exacte"] = rep == "o"
        sauver()
        print()
print("Terminé : les 40 réponses sont jugées.")
