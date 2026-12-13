"""Lot 7 : analyse des échecs du modèle seul (qwen3-1.7b Q4, température 0,3).
Rejoue chaque code raté avec ses tests, relève l'erreur Python réelle et la classe automatiquement
(syntaxe, nom inconnu, argument inventé, mauvaise valeur, temps dépassé...). Garde les 15 premiers échecs.
Sortie : resultats/echecs.jsonl et un tableau affiché. L'interprétation (causes, recommandation) est écrite par moi."""
import json
import os
import subprocess
import sys
import tempfile

CONFIG = "qwen3-1.7b_q4_t0.3"
SORTIE = "resultats/echecs.jsonl"


def rejouer(code, tests, delai=20):
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "essai.py")
        with open(f, "w", encoding="utf-8") as h:
            h.write(code + "\n" + tests + "\n")
        try:
            p = subprocess.run([sys.executable, "-I", f], cwd=d, capture_output=True, timeout=delai,
                               text=True, encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            return "Timeout", "délai dépassé"
    if p.returncode == 0:
        return "OK", ""
    lignes = [l for l in p.stderr.strip().splitlines() if l.strip()]
    derniere = lignes[-1] if lignes else "(pas de message)"
    return derniere.split(":")[0].strip(), derniere[:160]


def main():
    taches = {t["id"]: t for t in map(json.loads, open("data/taches.jsonl", encoding="utf-8")) if t}
    essais = [json.loads(l) for l in open("resultats/taches.jsonl", encoding="utf-8") if l.strip()]
    essais = [r for r in essais if r["config"] == CONFIG]
    echecs = []
    for r in sorted(essais, key=lambda r: (r["essai"], r["tid"])):
        classe, msg = rejouer(r["code"], taches[r["tid"]]["tests"])
        if classe != "OK":
            echecs.append({"tid": r["tid"], "essai": r["essai"], "classe": classe, "message": msg,
                           "code": r["code"][:500]})
    print(f"{len(echecs)} échecs sur {len(essais)} essais ; analyse des 15 premiers.\n")
    echecs = echecs[:15]
    with open(SORTIE, "w", encoding="utf-8") as f:
        for e in echecs:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    for e in echecs:
        print(f"{e['tid']} essai {e['essai']} | {e['classe']} | {e['message']}")
    compte = {}
    for e in echecs:
        compte[e["classe"]] = compte.get(e["classe"], 0) + 1
    print("\nRépartition :", compte)


if __name__ == "__main__":
    main()
