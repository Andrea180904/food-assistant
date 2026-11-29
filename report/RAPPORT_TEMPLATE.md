# Food Assistant — rapport (4 pages max, à exporter en PDF)

**Parcours Texte · thème « Chef anti-gaspi / Food Assistant »** · Groupe : … · Mineure IA générative 2026

## 1. Cas d'usage et corpus (≈ 0,5 page)
- Problème : cuisiner avec ce qu'on a, convertir, estimer le coût, préparer la liste de courses.
- Sources (≥ 2, exigé par l'énoncé) : **Wikibooks Cookbook** (N recettes, CC BY-SA) + **Open Food Facts** (M fiches, ODbL) + table de prix créée par nous (`data/ingredients.csv`, K ingrédients ; OFF n'a pas de prix fiables).
- Chiffres du corpus : voir `data/corpus/corpus_report.md` (taux d'ingrédients résolus : …).

## 2. Architecture (≈ 0,75 page) — insérer un schéma
Corpus → chunking → embeddings → index dense + BM25 → [N1 RAG] → [N2 agent : 6 outils, boucle bornée, confirmation] → [N3 hybride RRF].
Composants écrits **sans framework** : la boucle d'agent (`foodassistant/agent.py`), la validation de schéma et les règles métier (`tools.py`).

## 3. Choix justifiés par des mesures (≈ 1 page)
Reprendre `results/latest.md` (ablation) :
| Choix | Alternatives mesurées | Résultat | Décision |
|---|---|---|---|
| Découpage | whole / section / window | Recall@5 … | … |
| Recherche | dense / BM25 / hybride | Recall@5, MRR … | … |
| Modèle d'embeddings | … | … | … |
| Seuil d'abstention | `python eval.py --calibrate` | faux positifs/négatifs … | … |

## 4. Résultats niveaux 0 à 3 (≈ 0,75 page)
Coller le tableau de `results/latest.md` (Recall@5, MRR, exactitude, abstention, succès tâches, pass^3, tokens/requête, latence, coût en $).
Lecture : **qu'apporte chaque niveau, combien ça coûte, où ça échoue.** Exemple de formulation :
« Le RAG passe l'exactitude de …% à …% pour … tokens de plus ; l'agent ajoute … % de succès tâches mais multiplie les tokens par … ; l'hybride gagne … points de Recall@5 pour … »

## 5. Analyse de 5 échecs (≈ 0,75 page)
Générer la liste : `python scripts/list_failures.py`. Pour chacun : cas, ce qui s'est passé (trace), cause racine (retrieval ? prompt ? outil ? règle ?), correctif ou limite.
| # | Cas | Niveau | Symptôme | Cause | Suite |
|---|---|---|---|---|---|
| 1 | | | | | |

## 6. Limites et coût (≈ 0,25 page)
Tokens/requête par niveau, latence, coût en $ (gpt-6-luna : 0,10 $ / 0,50 $ par million de tokens), modèle utilisé ; limites : petit corpus, prix indicatifs, rule-based accuracy (précision du matching), pas de juge LLM calibré, etc.
