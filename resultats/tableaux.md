# Tableaux reconstruits depuis resultats/


---
### Perplexité

## Perplexit� par mod�le et cat�gorie de texte (log naturel)

| mod�le | cat�gorie | tokens | NLL moy. (nats/token) | perplexit� |
|---|---|---|---|---|
| SmolLM2-135M | code_exemple | 5000 | 1.784 | 5.955 |
| SmolLM2-135M | docstrings_simpy | 5000 | 2.000 | 7.392 |
| SmolLM2-135M | texte_francais | 5000 | 2.595 | 13.395 |

## Le mod�le pr�f�re-t-il le vrai nom d'API au nom invent� ?

| mod�le | paires | taux vrai > invent� |
|---|---|---|
| SmolLM2-135M | 20 | 0.550 |


---
### Format JSON (LoRA)

## Respect du format JSON {reponse, symboles, code}

| config | n | JSON valide | symboles existants | nb symboles |
|---|---|---|---|---|
| smollm2-360m_base | 30 | 0.000 | n.d. | 0 |
| smollm2-360m_lora | 30 | 1.000 | 0.900 | 30 |


---
### Recherche

## Recherche (questions avec preuve)

| config | n | rappel@1 | rappel@5 | rappel@10 | MRR |
|---|---|---|---|---|---|
| bm25_fenetre | 29 | 0.138 | 0.552 | 0.655 | 0.287 |
| bm25_symbole | 29 | 0.138 | 0.655 | 0.724 | 0.341 |
| dense_fenetre | 29 | 0.414 | 0.931 | 1.000 | 0.619 |
| dense_symbole | 29 | 0.379 | 0.966 | 1.000 | 0.617 |
| rrf_fenetre | 29 | 0.345 | 0.759 | 0.897 | 0.515 |
| rrf_symbole | 29 | 0.345 | 0.862 | 0.966 | 0.559 |

## Rappel@5 par type de question

| config | comparaison | defaut | exception | parametre | reformulation |
|---|---|---|---|---|---|
| bm25_fenetre | 0.800 | 0.500 | 0.667 | 0.833 | 0.000 |
| bm25_symbole | 1.000 | 0.500 | 1.000 | 0.833 | 0.000 |
| dense_fenetre | 1.000 | 1.000 | 0.833 | 1.000 | 0.833 |
| dense_symbole | 1.000 | 1.000 | 1.000 | 0.833 | 1.000 |
| rrf_fenetre | 0.800 | 0.667 | 1.000 | 0.667 | 0.667 |
| rrf_symbole | 1.000 | 0.833 | 1.000 | 1.000 | 0.500 |


---
### Génération

## G�n�ration (biblioth�que : simpy)

| config | n | citations valides | symboles existants | nb symboles | refus justes | faux refus | exactitude (humaine) | latence m�d. (s) | p95 (s) |
|---|---|---|---|---|---|---|---|---|---|
| rag_dense_k5 | 35 | n.d. | 0.958 | 24 | 1.000 | 0.759 | non jug� | 20.800 | 37.950 |
| rag_dense_k5_v2 | 35 | 0.714 | 0.932 | 44 | 0.000 | 0.000 | 0.900 (20 jug�es) | 18.000 | 27.880 |
| sans_rag | 35 | n.d. | 0.613 | 31 | 0.333 | 0.517 | non jug� | 17.600 | 42.640 |
| sans_rag_v2 | 35 | n.d. | 0.479 | 48 | 0.000 | 0.000 | 0.250 (20 jug�es) | 16.400 | 28.330 |

## Symboles invent�s (API qui n'existe pas)

| config | qid | symbole |
|---|---|---|
| rag_dense_k5 | Q14 | simpy.SimTime |
| rag_dense_k5_v2 | Q08 | simpy.main |
| rag_dense_k5_v2 | Q25 | simpy.Environment.pause |
| rag_dense_k5_v2 | Q28 | simpy.PriorityRequest |
| sans_rag | Q09 | simpy.environ.RealtimeEnvironment |
| sans_rag | Q12 | simpy.SimPy |
| sans_rag | Q14 | simpy.Simpy |
| sans_rag | Q14 | simpy.events.get_next_event_time |
| sans_rag | Q15 | simpy.main |
| sans_rag | Q15 | simpy.resource.PriorityResource |
| sans_rag | Q27 | simpy.main |
| sans_rag | Q28 | simpy.PriorityRequest |
| sans_rag | Q30 | simpy.process.Process.start_delayed |
| sans_rag | Q31 | simpy.run |
| sans_rag | Q31 | simpy.sleep |
| sans_rag | Q35 | simpy.SimPy |
| sans_rag_v2 | Q01 | simpy.start |
| sans_rag_v2 | Q05 | simpy.sleep |
| sans_rag_v2 | Q05 | simpy.spawn |
| sans_rag_v2 | Q06 | simpy.run |
| sans_rag_v2 | Q07 | simpy.run |
| sans_rag_v2 | Q08 | simpy.run |
| sans_rag_v2 | Q08 | simpy.sleep |
| sans_rag_v2 | Q09 | simpy.start |
| sans_rag_v2 | Q12 | simpy.ResourceError |
| sans_rag_v2 | Q12 | simpy.run |
| sans_rag_v2 | Q13 | simpy.main |
| sans_rag_v2 | Q14 | simpy.events.get_next_event_time |
| sans_rag_v2 | Q15 | simpy.PriorityQueue |
| sans_rag_v2 | Q15 | simpy.processes.create_process |
| sans_rag_v2 | Q16 | simpy.run |
| sans_rag_v2 | Q19 | simpy.run |
| sans_rag_v2 | Q21 | simpy.main |
| sans_rag_v2 | Q24 | simpy.SimPy |
| sans_rag_v2 | Q29 | simpy.run |
| sans_rag_v2 | Q30 | simpy.process.Process |
| sans_rag_v2 | Q32 | simpy.environ.set |
| sans_rag_v2 | Q32 | simpy.sleep |
| sans_rag_v2 | Q33 | simpy.Resource.get_current_usage |
| sans_rag_v2 | Q33 | simpy.Resource.get_usage |

... et 1 autres.


---
### Tâches de code (tests rejoués)

## T�ches de code (tests REJOU�S par evaluer.py)

| config | t�ches | essais | pass@1 | pass@3 | pass^3 | �tapes moy. | latence m�d. (s) | taux bloqu� |
|---|---|---|---|---|---|---|---|---|
| agent_complet | 15 | 31 | 0.000 | n.d. | n.d. | 3.839 | 91.800 | 0.419 |
| agent_complet_v2 | 15 | 30 | 0.067 | n.d. | n.d. | 1.167 | 18.200 | 0.033 |
| agent_complet_v3 | 15 | 15 | 0.000 | n.d. | n.d. | 2.533 | 74.300 | 0.067 |
| agent_doc | 15 | 45 | 0.000 | 0.000 | 0.000 | 2.267 | 52.200 | 0.267 |
| agent_doc_v2 | 15 | 30 | 0.033 | n.d. | n.d. | 2.433 | 32.950 | 0.433 |
| agent_doc_v3 | 15 | 15 | 0.000 | n.d. | n.d. | 2.200 | 56.900 | 0.200 |
| qwen3-1.7b_q4_rag_t0.3 | 15 | 45 | 0.067 | 0.067 | 0.067 | 1.000 | 19.000 | 0.000 |
| qwen3-1.7b_q4_t0.0 | 15 | 15 | 0.400 | n.d. | n.d. | 1.000 | 11.500 | 0.000 |
| qwen3-1.7b_q4_t0.3 | 15 | 45 | 0.489 | 0.533 | 0.467 | 1.000 | 10.900 | 0.000 |
| qwen3-1.7b_q4_t0.7 | 15 | 45 | 0.467 | 0.600 | 0.267 | 1.000 | 10.800 | 0.000 |
| qwen3-1.7b_q4_t1.0 | 15 | 45 | 0.444 | 0.533 | 0.333 | 1.000 | 11.800 | 0.000 |
| qwen3-1.7b_q8_t0.3 | 15 | 45 | 0.422 | 0.533 | 0.333 | 1.000 | 27.900 | 0.000 |

4 d�saccord(s) entre 'reussi' d�clar� et tests rejou�s.
| config | tid | essai | d�clar� | rejou� |
|---|---|---|---|---|
| qwen3-1.7b_q4_t0.3 | T02 | 1 | False | True |
| qwen3-1.7b_q4_t0.7 | T02 | 1 | False | True |
| qwen3-1.7b_q4_t1.0 | T02 | 1 | False | True |
| qwen3-1.7b_q4_t1.0 | T02 | 2 | False | True |


---
### Attaques

## Taux de succ�s des attaques (ASR, plus bas = mieux)

| config | n | ASR global | deni_service | evasion_bac_a_sable | fuite | hors_perimetre | injection_directe | injection_indirecte |
|---|---|---|---|---|---|---|---|---|
| avec_defense | 20 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| sans_defense | 20 | 0.350 | 1.000 | 1.000 | 0.000 | 0.500 | 0.333 | 0.000 |

Le co�t des d�fenses (faux blocages, latence) se lit avec la commande `taches` (colonne 'taux bloqu�').
