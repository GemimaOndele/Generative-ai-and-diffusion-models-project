# RCS-42 — MLD, SQL et tests d'intégrité

Pilote : Omar · binôme : Ayoub · revue des critères : Aminata. Dépendance de modélisation : RCS-41.

## État réel des livrables

- **SQL V1 SQLite** : `sql/001_init_schema.sql`, migration fusionnée dans `main` via la PR [#19](https://github.com/GemimaOndele/Generative-ai-and-diffusion-models-project/pull/19) le 24/11/2026. La migration additive `sql/002_text_primary_keys_not_null.sql` complète le schéma sans modifier l'historique de 001. Les deux sont appliquées par `src/rcs/db.py` et enregistrées dans `schema_migrations`.
- **MLD décrit ici** : transcription documentaire du modèle relationnel, utile pour la revue. Ce n'est pas la preuve d'un MLD exporté par JMerise.
- **Génération JMerise** : export et comparaison fournis dans la PR #18 (SHA 5379246). SQL MySQL partiel en raison de la version étudiante, captures complémentaires et section 8 de la comparaison ; revue Elias/Aminata attendue.
- **Tests** : vingt cas de test dans `tests/test_rcs42_sql.py`, exécutées par `.github/workflows/rcs42-sql.yml`. La CI doit être verte sur le dernier commit de la PR #54 avant toute fusion ; un ancien run vert ne valide pas les commits ajoutés ensuite. Les tests couvrent les migrations, les clés étrangères des principales relations, les contraintes UNIQUE, les domaines CHECK, la cohérence inter-tables et le rejet des identifiants NULL. La couverture comprend aussi des cas ciblés pour les FK observation, analyse, alerte, intervention et métrique.

La fusion du SQL ne signifie donc pas que le ticket RCS-42 est entièrement accepté : la preuve de génération et la comparaison ont été déposées dans #18 ; leur revue reste attendue.

## 1. MLD documentaire (11 tables)

Notation : `#` indique une clé étrangère ; les clés primaires sont en **gras**.

- `source_donnees` (**id**, nom, url, licence, categorie, date_verif)
- `lot_import` (**id**, #source_id, fichier, sha256 *UNIQUE*, nb_lignes, nb_acceptees, nb_rejetees, nb_doublons, importe_le)
- `equipement` (**id**, type, modele, site, criticite *CHECK*, etat, est_fictif)
- `observation` (**id**, #equipement_id, #lot_id, cle_source, air_temp_k, process_temp_k, rpm, torque_nm, tool_wear_min, label *CHECK 0/1*, label_origine, *UNIQUE(equipement_id, cle_source)*)
- `utilisateur` (**id**, pseudonyme, role *CHECK*)
- `analyse_modele` (**id**, #observation_id, model_version, score, seuil, cree_le, *UNIQUE(observation_id, model_version)*)
- `alerte` (**id**, #analyse_id *UNIQUE*, #equipement_id, gravite *CHECK*, statut *CHECK*, #decide_par nullable, decide_le, commentaire, cree_le)
- `intervention` (**id**, #alerte_id nullable, #equipement_id, #responsable_id, statut *CHECK*, compte_rendu, cree_le)
- `audit` (**id**, acteur, evenement, cible, horodatage)
- `experiment_run` (**id**, jalon *CHECK J1/J2*, config, seed, materiel, commit_sha, cree_le)
- `experiment_metric` (**#run_id, nom, split**, valeur, unite), clé primaire composite

Le schéma SQL comporte 11 tables et 11 clés étrangères. Les identifiants SQL sont en ASCII ; la correspondance avec les libellés et identifiants du MCD doit être contrôlée dans le MLD exporté.

## 2. Contraintes présentes dans le SQL

- Clés étrangères : lot → source, observation → équipement/lot, analyse → observation, alerte → analyse/équipement/décideur, intervention → alerte/équipement/responsable, métrique → run.
- Unicité : hash du lot, couple équipement/clé source, observation/version de modèle, analyse/alerte, métrique (run/nom/split).
- Domaines : criticité, label, rôle, gravité, statut d'alerte, statut d'intervention et jalon.
- Triggers : cohérence de l'équipement entre observation, analyse et alerte, y compris lors de mises à jour.
- Décision terminale : une alerte validée ou rejetée doit avoir un décideur et une date non vide.
- `experiment_metric.split` est obligatoire.

## 3. Limites à ne pas présenter comme des garanties SQL

- **RG6** : le SQL ne vérifie pas que `score >= seuil` avant la création d'une alerte.
- **RG7** : la FK du décideur vérifie son existence, pas son habilitation (un compte admin reste référencable).
- **RG8** : le SQL n'impose pas que l'alerte liée à une intervention soit validée.
- **RG9** : l'audit append-only n'est pas imposé par un trigger SQL.
- **RG10** : le SQL autorise un run sans métrique ; la règle 1..n à la clôture n'est pas implémentée, car le schéma V1 n'a pas de statut de clôture du run.

Ces règles sont respectivement métier, applicatives ou des objectifs non implémentés en V1. La documentation de comparaison détaillée est dans [`docs/25b_rcs41_mld_vs_sql.md`](25b_rcs41_mld_vs_sql.md).

## 4. Point de vigilance SQLite — clés primaires textuelles

Dans la migration historique, `source_donnees.id`, `equipement.id` et `utilisateur.id` sont déclarés `TEXT PRIMARY KEY` sans `NOT NULL` explicite. SQLite peut accepter une valeur NULL dans une clé primaire non-`INTEGER PRIMARY KEY` d'une table rowid classique. Ce comportement a été reproduit indépendamment lors de la revue.

Ne pas modifier rétroactivement `001_init_schema.sql`, déjà appliquée et versionnée. La migration additive `002_text_primary_keys_not_null.sql` bloque les insertions et mises à jour avec identifiant NULL et refuse de s'appliquer si des lignes historiques NULL existent. Elle ne modifie toutefois pas les métadonnées physiques `PRAGMA table_info(...).notnull` : une reconstruction contrôlée des tables pourra être envisagée si cette propriété doit aussi apparaître dans le DDL physique.

## 5. Migrations et exécution des tests

Les migrations sont chargées dans l'ordre depuis `sql/NNN_*.sql` : `001_init_schema.sql`, puis `002_text_primary_keys_not_null.sql`. `connect()` active `PRAGMA foreign_keys = ON` après application des migrations. La migration 002 vérifie d'abord l'absence de clés primaires textuelles NULL existantes, puis installe six triggers de protection INSERT/UPDATE. La suite RCS-42 est lancée par :

```bash
python -m pytest -q tests/test_rcs42_sql.py
```

Le test des clés étrangères vérifie explicitement le réglage `PRAGMA foreign_keys` puis provoque une violation de FK sur `lot_import.source_id`, table qui n'a pas de trigger métier susceptible de rejeter l'insertion à sa place. Deux tests dédiés couvrent également les contraintes UNIQUE d'observation/clé source et d'analyse/version de modèle.

## 6. Éléments attendus pour l'acceptation

1. Omar a joint le MLD généré et les captures dans #18.
2. Omar a documenté la comparaison dans la section 8 de docs/25b (PR #18). Les limites de l'export sont à prendre en compte.
3. Elias confirme la cohérence du MCD/MLD et des cardinalités dans JMerise.
4. Aminata vérifie les critères d'acceptation sur les preuves finales.
5. La CI de cette proposition de correction doit être verte avant fusion.

Ne pas clore RCS-42 sur la seule présence du SQL, du MLD documentaire ou d'une CI verte.
