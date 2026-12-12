"""Lot 4 : recherche dans la documentation de simpy.

Deux découpages du corpus (data/corpus/simpy.jsonl) x trois méthodes de recherche :
  - découpages : "symbole" (un passage = un symbole entier) et "fenetre" (fenêtres de 30 mots,
    pas de 15 mots, avec le nom du symbole recopié au début de chaque fenêtre) ;
  - méthodes : "bm25" (mots), "dense" (multilingual-e5-small) et "rrf" (fusion des deux rangs).
Pour chaque question de data/questions.jsonl, on garde les 10 meilleurs passages.
Sortie : resultats/recherche.jsonl. Ensuite :
    python evaluer.py recherche data/questions.jsonl resultats/recherche.jsonl
"""
import json
import math
import os
import re
import sys
import time

from rank_bm25 import BM25Okapi

CORPUS = "data/corpus/simpy.jsonl"
QUESTIONS = "data/questions.jsonl"
SORTIE = "resultats/recherche.jsonl"
MODELE_DENSE = "intfloat/multilingual-e5-small"
K = 10          # passages gardés par question
K_RRF = 60      # constante de la fusion RRF (valeur usuelle)
FENETRE, PAS = 30, 15


def lire(chemin):
    return [json.loads(l) for l in open(chemin, encoding="utf-8") if l.strip()]


# ---------------------------------------------------------------- découpages
def decouper_symbole(corpus):
    return [{"id": f"{e['id']}#0", "symbole": e["id"],
             "texte": f"{e['id']}{e['signature']}\n{e['doc']}".strip()} for e in corpus]


def decouper_fenetre(corpus):
    passages = []
    for e in corpus:
        entete = f"{e['id']}{e['signature']}\n"
        mots = e["doc"].split()
        debuts = list(range(0, max(1, len(mots) - FENETRE + PAS), PAS)) if len(mots) > FENETRE else [0]
        for k, d in enumerate(debuts):
            passages.append({"id": f"{e['id']}#{k}", "symbole": e["id"],
                             "texte": entete + " ".join(mots[d:d + FENETRE])})
    return passages


# ---------------------------------------------------------------------- BM25
def mots(texte):
    """Mots en minuscules ; les noms pointés et en CamelCase sont aussi coupés en morceaux."""
    sortie = []
    for m in re.findall(r"[A-Za-z0-9_]+", texte):
        sortie.append(m.lower())
        for morceau in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", m.replace("_", " ")):
            if morceau.lower() != m.lower():
                sortie.append(morceau.lower())
    return sortie


def rangs_bm25(passages, questions):
    bm25 = BM25Okapi([mots(p["texte"]) for p in passages])
    res = []
    for q in questions:
        scores = bm25.get_scores(mots(q["question"]))
        res.append(sorted(range(len(passages)), key=lambda i: -scores[i]))
    return res


# --------------------------------------------------------------------- dense
_modele = None


def encoder(textes, prefixe):
    """Vecteurs normalisés de multilingual-e5-small (moyenne des tokens, préfixe query:/passage:)."""
    global _modele
    import torch
    from transformers import AutoModel, AutoTokenizer
    if _modele is None:
        _modele = (AutoTokenizer.from_pretrained(MODELE_DENSE), AutoModel.from_pretrained(MODELE_DENSE).eval())
    tok, mod = _modele
    vecs = []
    with torch.no_grad():
        for i in range(0, len(textes), 16):
            lot = tok([prefixe + t for t in textes[i:i + 16]], padding=True, truncation=True,
                      max_length=512, return_tensors="pt")
            h = mod(**lot).last_hidden_state
            m = lot["attention_mask"].unsqueeze(-1).float()
            v = (h * m).sum(1) / m.sum(1)
            vecs.append(torch.nn.functional.normalize(v, dim=1))
    return torch.cat(vecs)


def rangs_dense(passages, questions):
    P = encoder([p["texte"] for p in passages], "passage: ")
    Q = encoder([q["question"] for q in questions], "query: ")
    scores = Q @ P.T
    return [scores[i].argsort(descending=True).tolist() for i in range(len(questions))]


# ----------------------------------------------------------------------- RRF
def fusion_rrf(rangs_a, rangs_b):
    res = []
    for a, b in zip(rangs_a, rangs_b):
        score = {}
        for liste in (a, b):
            for r, i in enumerate(liste, 1):
                score[i] = score.get(i, 0.0) + 1.0 / (K_RRF + r)
        res.append(sorted(score, key=lambda i: -score[i]))
    return res


def main():
    corpus, questions = lire(CORPUS), lire(QUESTIONS)
    os.makedirs(os.path.dirname(SORTIE), exist_ok=True)
    lignes = 0
    with open(SORTIE, "w", encoding="utf-8") as f:
        for nom, decoupe in (("symbole", decouper_symbole), ("fenetre", decouper_fenetre)):
            passages = decoupe(corpus)
            debut = time.time()
            r_bm25 = rangs_bm25(passages, questions)
            r_dense = rangs_dense(passages, questions)
            r_rrf = fusion_rrf(r_bm25, r_dense)
            print(f"découpage {nom} : {len(passages)} passages ({time.time() - debut:.0f} s)")
            for methode, rangs in (("bm25", r_bm25), ("dense", r_dense), ("rrf", r_rrf)):
                for q, ordre in zip(questions, rangs):
                    f.write(json.dumps({"qid": q["id"], "config": f"{methode}_{nom}",
                                        "passages": [passages[i] for i in ordre[:K]]},
                                       ensure_ascii=False) + "\n")
                    lignes += 1
    print(f"{lignes} lignes écrites dans {SORTIE}")


if __name__ == "__main__":
    main()
