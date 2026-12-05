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
| MLD effectivement généré depuis JMerise | Non démontré par SQL/CI | Validation humaine | Omar doit joindre l'export et la comparaison |
| Cardinalités sérialisées et cohérence du MCD | Non démontré par les tests SQL | Validation visuelle | Revue JMerise indépendante attendue |

## Points de revue proposés

- La migration additive 002 bloque désormais les identifiants NULL à l'insertion et à la mise à jour. Une future reconstruction de tables pourra, si nécessaire, rendre aussi le drapeau physique `NOT NULL` visible dans `PRAGMA table_info`.
- Garder RG6/RG7/RG8/RG9/RG10 explicitement séparées des garanties SQL tant qu'elles ne sont pas implémentées et testées.
