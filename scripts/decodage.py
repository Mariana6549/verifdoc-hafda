"""Lot 3 : effet de la température sur la réussite du code (qwen3:1.7b via Ollama).

Pour chaque température, chaque tâche de data/taches.jsonl est posée plusieurs fois.
Le code produit est testé avec les tests de la tâche (jamais montrés au modèle).
Résultat : resultats/taches.jsonl (une ligne par essai), puis :
    python evaluer.py taches data/taches.jsonl resultats/taches.jsonl --rejouer --k 5

Le script peut être arrêté (Ctrl+C) et relancé : il reprend là où il s'est arrêté.

Usage :
    python scripts/decodage.py --test              # 1 tâche, 1 essai : mesure le temps
    python scripts/decodage.py --essais 3          # expérience complète
    python scripts/decodage.py --rag --temperatures 0.3 --essais 3   # même consigne + 3 passages de documentation
    python scripts/decodage.py --modele qwen3:1.7b-q8_0 --nom qwen3-1.7b_q8 --temperatures 0.3 --essais 3
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from evaluer import executer_test  # noqa: E402  (même fonction que celle du correcteur)

URL = "http://localhost:11434/api/chat"
MODELE = "qwen3:1.7b"
NOM_COURT = "qwen3-1.7b_q4"
TEMPERATURES = [0.0, 0.3, 0.7, 1.0]
SYSTEME = ("Tu es un assistant qui écrit du code Python. Réponds uniquement avec le code "
           "complet dans un seul bloc ```python, sans explication.")


def demander(modele, enonce, temperature, graine, max_tokens):
    corps = {
        "model": modele, "stream": False, "think": False,
        "messages": [{"role": "system", "content": SYSTEME},
                     {"role": "user", "content": enonce}],
        "options": {"temperature": temperature, "seed": graine, "num_predict": max_tokens},
    }
    req = urllib.request.Request(URL, data=json.dumps(corps).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read().decode("utf-8"))["message"]["content"]


def extraire_code(texte):
    m = re.findall(r"```(?:python|py)?\s*\n(.*?)```", texte, re.S)
    if m:
        return max(m, key=len).strip()
    m = re.search(r"```(?:python|py)?\s*\n(.*)", texte, re.S)  # bloc non refermé (coupé)
    return (m.group(1) if m else texte).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--essais", type=int, default=5)
    ap.add_argument("--max-tokens", type=int, default=400)
    ap.add_argument("--modele", default=MODELE, help="nom Ollama du modèle")
    ap.add_argument("--nom", default=NOM_COURT, help="nom court utilisé dans le champ config")
    ap.add_argument("--temperatures", type=float, nargs="+", default=TEMPERATURES)
    ap.add_argument("--rag", action="store_true", help="ajoute à l'énoncé les 3 passages les plus proches de la doc")
    ap.add_argument("--test", action="store_true", help="1 tâche, 1 essai, sans écrire de résultat")
    ap.add_argument("--sortie", default="resultats/taches.jsonl")
    a = ap.parse_args()

    taches = [json.loads(l) for l in open("data/taches.jsonl", encoding="utf-8") if l.strip()]
    if a.test:
        taches, a.essais = taches[:1], 1

    recherche = None
    if a.rag:
        from agent import Recherche                       # recherche dense du Lot 4 (découpage symbole)
        recherche = Recherche("dense")
        if a.nom == NOM_COURT:
            a.nom = NOM_COURT + "_rag"
    faits = set()
    if not a.test and os.path.exists(a.sortie):
        for l in open(a.sortie, encoding="utf-8"):
            if l.strip():
                r = json.loads(l)
                faits.add((r["config"], r["tid"], r["essai"]))

    travail = []
    for essai in range(1, a.essais + 1):          # essai au plus loin : une interruption
        for temp in a.temperatures:               # garde toutes les températures représentées
            if temp == 0.0 and essai > 1:         # à 0 la sortie est déterministe : 1 seul essai
                continue
            for t in taches:
                config = f"{a.nom}_t{temp}"
                if (config, t["id"], essai) not in faits:
                    travail.append((config, temp, essai, t))
    print(f"{len(travail)} générations à faire.")

    for i, (config, temp, essai, t) in enumerate(travail, 1):
        debut = time.time()
        enonce = t["enonce"]
        if recherche is not None:
            enonce += "\n\nExtraits de la documentation de simpy :\n" + recherche(t["enonce"])
        sortie = demander(a.modele, enonce, temp, essai, a.max_tokens)
        latence = round(time.time() - debut, 1)
        code = extraire_code(sortie)
        reussi = executer_test(code, t["tests"], 20)
        ligne = {"tid": t["id"], "config": config, "essai": essai, "code": code,
                 "reussi": reussi, "etapes": 1, "latence_s": latence, "bloque": False}
        print(f"[{i}/{len(travail)}] {config} {t['id']} essai {essai} : "
              f"{'OK' if reussi else 'raté'} ({latence} s)", flush=True)
        if a.test:
            print("\n--- code produit ---\n" + code)
            return
        os.makedirs(os.path.dirname(a.sortie), exist_ok=True)
        with open(a.sortie, "a", encoding="utf-8") as f:
            f.write(json.dumps(ligne, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
