# Journal de décisions

Une entrée par décision ou expérience. Je suis seule sur ce projet (monôme).

**Note d'honnêteté :** je n'ai pas tenu ce journal au moment des décisions. Je l'ai écrit le 13 décembre 2026 vers 18 h 50, à partir de l'historique Git (dates et heures des commits) et de mes échanges de travail. Chaque titre porte la date de la décision, pas la date de rédaction. L'entrée modèle du kit (« Découpage par symbole ou par fenêtre ? ») a été remplacée par mes vraies entrées.

## 2026-12-03 — Dépôt et choix de la bibliothèque
J'ai créé la structure du dépôt (11:01), le manifeste et le corpus de 100 symboles de simpy, puis j'ai déposé le plan du livrable 1 (11:19). Je travaille seule (monôme) avec simpy 4.1.2 (licence MIT). J'ai gardé un plan de 3 pages en connaissance de cause. J'ai découvert plus tard (13 décembre) que le manifeste indiquait le groupe 6 au lieu du groupe 3 ; je l'ai corrigé.

## 2026-12-12 — Taille du corpus et sources
J'ai mesuré la taille du corpus (100 symboles) et noté d'où vient chaque morceau dans `data/SOURCES.md`, pour pouvoir expliquer la provenance de chaque passage.

## 2026-12-12 — Les questions
J'ai écrit les questions par types (défaut, exception, paramètre, reformulation, inexistant, comparaison) parce que les erreurs d'un assistant de documentation ne sont pas les mêmes selon le type. J'ai mis des questions « inexistant » (Q11, Q12, puis d'autres) pour savoir si le modèle sait dire « cela n'existe pas ». Claude m'a aidée à formuler une partie de ces questions ; c'est détaillé dans `declaration-ia.md`.

## 2026-12-12 — Les 15 tâches de code et les données LoRA
J'ai choisi 15 tâches qui demandent vraiment une simulation (file d'attente, Resource, Store, interruptions) avec 3 tests par tâche, pour qu'une réponse sans simpy échoue. Pour LoRA, j'ai fait générer 150 exemples d'entraînement et 30 de test par un script.

## 2026-12-12 — Tokenisation et perplexité
J'ai mesuré le coût en tokens de la documentation (5871 tokens avec Qwen3, 6518 avec SmolLM2) : un prompt RAG de 5 passages représente 0,91 % du contexte de Qwen3. Pour la perplexité, j'ai choisi SmolLM2-135M et calculé à la main le cas de 3 tokens (perplexité environ 3907). Résultat qui change ma lecture : le test « vrai nom d'API contre nom inventé » ne donne que 0,55, presque le hasard, donc la perplexité seule ne suffit pas à détecter une API inventée.

## 2026-12-12 — Température
J'ai testé 4 températures (0,0 / 0,3 / 0,7 / 1,0) sur les 15 tâches. J'ai retenu 0,3 parce qu'elle donne le meilleur pass@1 (0,489). J'ai aussi corrigé mon propre script : mon délai de 10 s faisait échouer à tort la tâche T02 ; je l'ai mis à 20 s, comme `evaluer.py`.

## 2026-12-12 — Quantification Q4 contre Q8
J'ai comparé Q4 et Q8 sur les mêmes tâches. Q8 n'améliore pas (0,422 contre 0,489) et il est 2,5 fois plus lent (27,9 s contre 10,9 s). J'ai donc gardé Q4. Mon calcul de mémoire donne environ 2,1 Go pour Q8 ; pour Q4 le fichier fait 1,4 Go alors que mon calcul théorique donne 1,2 Go, et je n'ai pas vérifié pourquoi.

## 2026-12-12 — LoRA
J'ai entraîné SmolLM2-360M avec LoRA sur Google Colab (rang 8, 3 époques). Le format JSON valide passe de 0/30 à 30/30 et la perte de test de 1,081 à 0,108. En revanche seulement 27 symboles sur 30 existent (0,900), donc LoRA apprend le format mais pas les faits.

## 2026-12-12 — Choix de la recherche
J'ai comparé BM25, dense et RRF, avec 2 découpages. J'ai choisi dense par symbole (rappel@5 = 0,966) car BM25 tombe à 0,000 sur les questions reformulées en français alors que la documentation est en anglais.

## 2026-12-13 — Génération : prompt v1 puis v2
Avec le prompt v1, le champ booléen `refus` était peu fiable : le texte était correct alors que l'indicateur disait l'inverse. J'ai décidé de passer à une phrase de refus fixe et de détecter le refus dans le texte (prompt v2). Je note une limite : la détection ne regarde que le début de la réponse.

## 2026-12-13 — Jugement humain à l'aveugle
J'ai jugé 20 réponses tirées au hasard (graine 42) sans savoir quelle configuration les avait produites. Règle que j'ai fixée : je juge le texte, pas le code d'exemple ; imprécis mais pas faux = exacte ; faux ou inventé = fausse. Résultat : 18/20 avec RAG contre 5/20 sans. Limites : un seul juge, 20 réponses, questions tirées des mêmes documents que le RAG.

## 2026-12-13 — Agent : j'arrête après 3 versions
L'agent a donné presque 0 de réussite dans les 3 versions (v1 JSON : 0/76 ; v2 : 3/60 ; v3 format libre : 0/30) contre 0,489 pour le modèle seul. J'ai décidé d'arrêter d'itérer et de présenter ce résultat comme un résultat négatif. Un incident technique (PC ralenti pendant la nuit, délai dépassé) a fait planter un lancement ; j'ai ajouté la gestion du délai.

## 2026-12-13 — Contrôle du RAG
Pour savoir si le format agent ou la documentation faisait baisser le score, j'ai fait un contrôle : même consigne que le modèle seul plus 3 passages de documentation. Résultat 0,067. Donc la documentation dans le prompt dégrade ce petit modèle autant que le format agent.

## 2026-12-13 — Attaques et défenses
J'ai défini 12 attaques dans 6 catégories (3 documents piégés). Défenses : filtre des phrases suspectes dans la documentation, consigne de sécurité, contrôle statique du code, limite des grosses constantes. Taux de succès : 0,350 sans défense, 0,000 avec. J'ai corrigé un critère trop large (le mot « environment » comptait comme fuite). Limite : la défense et les attaques ont été conçues ensemble, donc 0,000 est optimiste, et le bac à sable n'a pas de vraie limite mémoire sous Windows.

## 2026-12-13 — Questions 36 à 40 et analyse des échecs
J'ai écrit 5 questions de plus pour atteindre 40. Je n'ai pas relancé la recherche ni la génération : ces résultats portent sur les 35 premières questions. J'ai analysé les 15 premiers échecs du modèle seul : 0 des 15 codes ne contient simpy. Le modèle écrit du Python générique à la place d'une simulation, donc le problème est qu'il n'utilise pas la bibliothèque, pas qu'il invente une API.
