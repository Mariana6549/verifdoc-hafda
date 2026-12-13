# Déclaration d'usage de l'IA

J'ai utilisé l'assistant **Claude (Anthropic)**, dans l'application de chat, pendant tout le projet. Il m'a guidée étape par étape.

## Ce que Claude a fait
- Écrit les scripts du dépôt (`scripts/` : tokenisation, perplexité, décodage, LoRA pour Colab, courbes, recherche, génération, jugement, agent, attaques, analyse des échecs) ; je les ai lancés moi-même et je lui ai renvoyé les résultats.
- Proposé les phrases de la plupart des questions Q01 à Q35 et les 15 tâches avec leurs tests ; je les ai recopiées dans le dépôt et relues. Seules Q36 à Q40 ont été écrites par moi, avec mes mots ; Claude a seulement ajouté les champs techniques (preuves, réponse attendue).
- Écrit le générateur des données LoRA, les 12 attaques et leurs défenses, les 3 documents piégés.
- Pour le jugement humain à l'aveugle : j'ai collé chaque réponse et Claude m'a donné une décision exacte/fausse avec sa raison ; les règles viennent de notre discussion.
- Rédigé les brouillons de ce fichier, de `contribution.md`, du journal et du rapport à partir de mes résultats réels.

## Ce que j'ai fait
Lancer chaque expérience sur ma machine ou sur Colab, vérifier les sorties, corriger avec Claude les erreurs rencontrées, décider de garder Q4 plutôt que Q8, d'arrêter l'agent après 3 versions et de présenter ce résultat comme négatif.

## Limites
Je n'ai pas pu vérifier moi-même chaque ligne du code écrit par Claude. Certaines décisions de jugement ont été prises avec lui, pas seule. Le quota de l'assistant a été dépassé pendant le projet.
