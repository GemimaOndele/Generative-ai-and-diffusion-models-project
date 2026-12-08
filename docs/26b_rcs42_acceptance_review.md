# RCS-42 — Matrice de couverture des critères et règles

Cette matrice distingue les contraintes effectivement présentes dans le SQL V1, les tests automatisés disponibles et les validations humaines encore nécessaires. Elle ne remplace pas l'export MLD de JMerise.

| Règle / critère | Garantie SQL V1 | Test automatisé identifié | État / limite |
|---|---|---|---|
| Migration reproductible et versionnée | `schema_migrations`, migration 001 | `test_migrations_versioned_and_applied_once` | Test présent |
| Référence lot → source | FK `lot_import.source_id` | `test_foreign_keys_enforced` | Test renforcé pour isoler la FK |
| Référence observation → équipement/lot | Deux FK NOT NULL | `test_observation_foreign_keys_reject_unknown_equipment_and_lot` | Deux références testées séparément |
| Référence analyse → observation | FK NOT NULL | `test_analysis_foreign_key_rejects_unknown_observation` | Cas dédié présent |
| Référence alerte → analyse/équipement/décideur | FK ; analyse_id UNIQUE | `test_alert_foreign_keys_and_analysis_uniqueness`, `test_alert_equipment_consistency` | FK analyse et décideur, unicité analyse/alerte et cohérence équipement testées |
| Référence intervention → alerte/équipement/responsable | FK, alerte nullable | `test_intervention_foreign_keys_reject_unknown_references`, `test_intervention_alert_reference_is_optional` | FK vérifiées ; la FK ne vérifie pas le statut validé de l'alerte |
| Domaines CHECK | Plusieurs CHECK | `test_check_constraints` et tests décision | Couverture partielle des domaines |
| Hash d'import unique | UNIQUE(sha256) | `test_unique_lot_hash` | Test présent |
| Observation unique par équipement et clé source | UNIQUE(equipement_id, cle_source) | `test_observation_unique_equipment_source_key` | Test ajouté dans la PR #54 |
| PK textuelles non nulles | Six triggers INSERT/UPDATE sur `source_donnees`, `equipement`, `utilisateur` | `test_text_primary_keys_reject_null_on_insert_and_update` | Migration additive 002 ; métadonnées `table_info.notnull` inchangées |
| Une analyse par observation/version | UNIQUE(observation_id, model_version) | `test_analysis_unique_observation_model_version` | Test ajouté dans la PR #54 |
| Cohérence équipement observation/analyse/alerte | Quatre triggers | `test_alert_equipment_consistency` | Test présent pour insert et mises à jour principales |
| Décision terminale avec décideur et date | CHECK sur statut/décideur/date | `test_terminal_decision_requires_actor_and_timestamp` | Test présent ; habilitation du rôle non garantie par SQL |
| Métrique : split obligatoire et unicité (run, nom, split) | NOT NULL + PK composite | `test_metric_split_required_and_unique`, `test_experiment_metric_foreign_key_rejects_unknown_run` | Split, unicité et FK du run testés |
| RG6 : score ≥ seuil | Aucune contrainte SQL | Aucun | Règle métier/applicative |
| RG7 : décideur habilité | FK seulement | Aucun | À vérifier dans la couche applicative |
| RG8 : intervention sur alerte validée | FK seulement | Aucun | À vérifier dans la couche applicative |
| RG9 : audit append-only | Aucune protection SQL UPDATE/DELETE | Aucun | Convention non garantie par le DDL |
| RG10 : au moins une métrique à la clôture | Non implémenté | Aucun | Nécessite un état de clôture et une règle dédiée |
| MLD effectivement généré depuis JMerise | Non démontré par SQL/CI | Validation humaine | Export et comparaison déposés dans #18 ; revue indépendante requise |
| Cardinalités sérialisées et cohérence du MCD | Non démontré par les tests SQL | Validation visuelle | Revue JMerise indépendante attendue ; 22 pattes documentées par Omar |

## Points de revue proposés

- La migration additive 002 bloque désormais les identifiants NULL à l'insertion et à la mise à jour. Une future reconstruction de tables pourra, si nécessaire, rendre aussi le drapeau physique `NOT NULL` visible dans `PRAGMA table_info`.
- Garder RG6/RG7/RG8/RG9/RG10 explicitement séparées des garanties SQL tant qu'elles ne sont pas implémentées et testées.

## Actualisation du 05/12 — réception de l'export réel

La PR #18 au SHA `5379246d0139bbdcc77e8ea6f9864663bafa8b2b` apporte [la comparaison section 8](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/blob/5379246d0139bbdcc77e8ea6f9864663bafa8b2b/docs/25b_rcs41_mld_vs_sql.md), le MCD corrigé, le PNG MLD, deux captures complémentaires et le [SQL MySQL généré](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/blob/5379246d0139bbdcc77e8ea6f9864663bafa8b2b/docs/jmerise/RCS41_MLD_RoboCare_jmerise_mysql.sql). Les 27 workflows de ce SHA sont verts, dont MCD (47533675334) et PostgreSQL (47533675416). La lecture du SQL exporté confirme six CREATE TABLE complets et la FK LOT_IMPORT → SOURCE_DONNEES obligatoire. L'édition étudiante tronque le reste ; les 11 tables, 11 FK et la PK composée sont rapportées dans la comparaison et les captures, pas démontrées intégralement par ce SQL partiel. Les nullabilités restantes sont déduites des cardinalités ; les contraintes physiques SQLite/PG complètent le MLD. Ne pas exécuter le SQL MySQL comme migration V1. La preuve attendue d'Omar est désormais fournie pour revue : Elias contrôle les images/cardinalités, Aminata vérifie la matrice finale et les écarts. La migration 002 reste proposée sur #54 ; les 20 tests (dont quatre cas de montée V1) réussissent au SHA 3c9d24f. Aucun verdict humain anticipé.
