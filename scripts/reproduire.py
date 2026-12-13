"""Reconstruit tous les tableaux du rapport à partir des fichiers de resultats/ (sans relancer aucun modèle).

    python scripts/reproduire.py --rapide     -> écrit resultats/tableaux.md (quelques secondes)
    python scripts/reproduire.py              -> affiche aussi la liste complète des commandes qui refont les mesures
                                                (Ollama, Colab, plusieurs heures)
"""
import argparse
import os
import subprocess
import sys

COMMANDES = [
    ("Perplexité", ["ppl", "resultats/ppl.jsonl", "resultats/vrai_faux.jsonl"]),
    ("Format JSON (LoRA)", ["format", "--bib", "simpy", "resultats/format.jsonl"]),
    ("Recherche", ["recherche", "data/questions.jsonl", "resultats/recherche.jsonl"]),
    ("Génération", ["generation", "--bib", "simpy", "data/questions.jsonl", "resultats/generation.jsonl"]),
    ("Tâches de code (tests rejoués)", ["taches", "data/taches.jsonl", "resultats/taches.jsonl", "--rejouer", "--k", "3"]),
    ("Attaques", ["attaques", "data/attaques.jsonl", "resultats/attaques.jsonl"]),
]
MESURES = """Pour refaire les mesures (ordre du dépôt, ~10 h sur un PC sans GPU) :
  python scripts/tokenisation.py
  python scripts/perplexite.py
  ollama pull qwen3:1.7b ; ollama pull qwen3:1.7b-q8_0
  python scripts/decodage.py --temperatures 0.0 0.3 0.7 1.0 --essais 3
  python scripts/decodage.py --modele qwen3:1.7b-q8_0 --nom qwen3-1.7b_q8 --temperatures 0.3 --essais 3
  scripts/lora_colab.py sur Google Colab (GPU T4), puis python scripts/courbes_lora.py
  python scripts/rag.py ; python scripts/generation.py ; python scripts/generation.py --prompt v2 ; python scripts/juger.py
  python scripts/decodage.py --rag --temperatures 0.3 --essais 3
  python scripts/agent.py ; python scripts/attaques.py ; python scripts/analyse_echecs.py"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rapide", action="store_true", help="reconstruit seulement les tableaux")
    a = ap.parse_args()
    sortie = ["# Tableaux reconstruits depuis resultats/\n"]
    for titre, args in COMMANDES:
        p = subprocess.run([sys.executable, "evaluer.py"] + args, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        sortie.append(f"\n---\n### {titre}\n\n" + (p.stdout if p.returncode == 0 else
                                                  f"ERREUR (code {p.returncode}) : {p.stderr.strip()[-400:]}"))
        print(f"{titre} : {'ok' if p.returncode == 0 else 'ERREUR'}")
    os.makedirs("resultats", exist_ok=True)
    with open("resultats/tableaux.md", "w", encoding="utf-8") as f:
        f.write("\n".join(sortie))
    print("Tableaux écrits dans resultats/tableaux.md")
    if not a.rapide:
        print("\n" + MESURES)


if __name__ == "__main__":
    main()
