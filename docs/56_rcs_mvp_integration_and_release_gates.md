# RoboCare Sentinel — MVP contrôlé : parcours, données et critères de passage

Référentiel de réalisation 05/12/2026. Socle main a660eace7e800e94cfabc73095828bc21d7d7236 ; intégration proposée dans PR #53, sans remplacement du schéma SQLite V1. Soutenance annoncée vendredi 18/12, 15h15–19h30 ; format individuel à confirmer.

## Composants livrés sur la branche de rôle
| Composant | Contrôle exécutable | Limite |
|---|---|---|
| RCS-54 historique | Projection SQLite lecture seule, alerte validée → intervention → trace d'audit ; métadonnées canoniques S04 importées depuis le registre du pipeline ; source altérée exclue | POC AI4I industriel, recette navigateur et revue à réaliser |
| RCS-21/30/54/66 workflow | `src/rcs/demo_workflow.py` : état et identifiants de ressource détenus par le service, transitions autorisées via `access_policy.py`, audit minimal, refus et non-répétition | Service en mémoire, deux dossiers fictifs distincts (incident/intervention et remplacement/devis). Pas d'IAM, API exposée, persistance, achat ou commande machine |
| RCS-38/66 contrôle données | `src/rcs/data_preflight.py` : réutilise le contrat V1, contrôle métadonnées sources, format, cohérence, doublons, compteurs et codes d'erreur sans contenu brut | Précontrôle distinct de l'ingestion, pas de certification de droits, pas de drift ni traitement multimodal implémenté |
| RCS-69 | `planning/rcs69_prospective_candidate.json` : 10 cas fictifs concrets, 7 labels binaires et 3 tests limites distincts | À ratifier avant toute campagne ; ne pas ajuster modèle ou seuil sur ces entrées |
| RCS-74/81 | `planning/rcs81_prospective_candidate.json` : 10 cas documentaires originaux, 8 références fictives et grille d'attendus | Pending, aucun gel ni appel LLM ; distinct de #50–52 historiques |

## Recette
```bash
python -m unittest discover -s tests -p test_rcs54_intervention_history.py -v
python -m unittest discover -s tests -p test_rcs_multiuser_policy.py -v
python -m unittest discover -s tests -p test_rcs_demo_workflow.py -v
python -m unittest discover -s tests -p test_rcs_data_preflight.py -v
```
Le workflow dédié du commit c7a8317c9dbe11367694961103bccbff57723cc2 a exécuté ces suites et la compilation de la vue Streamlit avec succès : [run 47514102330](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/actions/runs/47514102330). 26 workflows réussis à ce commit. Les nouveaux manifestes sont des propositions sans résultat expérimental. Un compte rendu de CI final doit référencer le SHA courant.

## Dépendances et revue
- RCS-38 : recette manuelle UX de la PR #32 sur le SHA courant ; revue indépendante. Le nouveau précontrôle est un complément #53 et non un remplacement.
- RCS-54 : revue Omar/Aminata, recette de l'interface et intégration du service aux parcours. Les contrôles applicatifs sont exécutés sur données fictives.
- RCS-69 : source/modalité, labels et configuration entraînement/validation indépendants, choix métrique et gel préalable par l'équipe. RCS-70/71/72/73 après gel.
- RCS-74/81 : corpus, modèles et seuils ratifiés avec Aminata/Elias/Omar avant RCS-77 ; ne pas remplir freeze_commit rétroactivement.
- RCS-91 → 92 → 93/94 → 95 ; sécurité, capacité, preuves, coûts. Aucun GO technique sans inférence réelle attestée.
- RCS-13 : autoévaluations manquantes ; RCS-90 : déclarations de temps, factures/hypothèses et revue financière. Aucun score ni coût inventé.

Règles de réalisation : cinq branches permanentes protégées ; PR de rôle revue indépendamment, CI verte, merge commit ; aucune fusion forcée, aucun déploiement payant. Les extensions métier restent distinctes des validations V1. L'authentification, les vues par rôle, l'API intégrée, le stockage sécurisé et la production sont des lots à développer/recetter, non des capacités déjà déployées.
