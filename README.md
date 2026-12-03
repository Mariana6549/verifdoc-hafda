# VérifDoc : assistant de documentation pour `<bibliothèque>`

> Binôme : Prénom NOM, Prénom NOM · Groupe n° … · Cours « Grands modèles de langage », 2026

Une phrase sur ce que fait le système et le résultat principal (un chiffre).

## Matériel utilisé
Processeur, RAM, système, GPU ou non. Tous les chiffres du rapport ont été obtenus sur cette machine.

## Installation
```bash
python -m venv .venv && .venv\Scripts\activate      # Windows  (Linux/macOS : source .venv/bin/activate)
pip install -r requirements.txt
ollama pull qwen3:1.7b                               # modèles utilisés : voir verifdoc.json
python outils/extraire_doc.py <bibliothèque> data/corpus/<bibliothèque>.jsonl
```

## Reproduction
| Commande | Durée sur notre machine | Ce qu'elle produit |
|---|---|---|
| `python scripts/reproduire.py --rapide` | < 5 min | tableaux et figures du rapport à partir de `resultats/` |
| `python scripts/reproduire.py --complet` | ~ x h | relance toutes les expériences et réécrit `resultats/` |
| `python evaluer.py ...` | secondes | chaque tableau du rapport (voir section 4 du rapport) |

## Organisation du dépôt
(arborescence, une ligne par dossier)

## Utilisation
Exemple de question, de tâche, et sortie obtenue.

## Limites connues
Ce que le système ne fait pas bien, avec renvoi au rapport.

## Licences
Code : MIT (fichier LICENSE). Documentation indexée : licence de `<bibliothèque>` (voir data/SOURCES.md). Modèles : voir verifdoc.json.
