# Déclaration d'usage de l'IA

J'ai utilisé l'assistant **Claude (Anthropic)**, dans l'application de chat, pendant tout le projet. Il m'a guidée étape par étape.

## Ce que Claude a fait
- Écrit les scripts du dépôt (`scripts/` : tokenisation, perplexité, décodage, LoRA pour Colab, courbes, recherche, génération, jugement, agent, attaques, analyse des échecs) ; je les ai lancés moi-même et j'ai fait une interpretation, des hypothèses,  puis je lui ai renvoyé tout pour qu'il me valide.
- Proposé quelques phrases des questions;
- Écrit le générateur des données LoRA, les 12 attaques et leurs défenses, les 3 documents piégés.
- Pour le jugement humain à l'aveugle (20 réponses), j'ai vérifié chaque verdict avec Claude avant de le saisir : il me donnait son avis exacte ou fausse avec la raison, et les cas limites ont été tranchés avec lui selon une règle fixée ensemble (je juge le texte, pas le code d'exemple).

## Ce que j'ai fait
Lancer chaque expérience sur ma machine ou sur Colab, vérifier les sorties, corriger avec Claude les erreurs rencontrées, décider de garder Q4 plutôt que Q8, d'arrêter l'agent après 3 versions et de présenter ce résultat comme négatif.

## Limites
Mes verdicts de jugement ont été vérifiés avec lui avant d'être saisis, donc ils ne sont pas totalement indépendants.