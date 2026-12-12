# RCS-41 : MLD dérivé du MCD JMerise et comparaison au SQL canonique (#19)

Statut (05/12/2026) : **MLD réellement généré par JMerise, voir section 8.** Les sections 1 à 3 restent la grille de contrôle documentaire ; la section 8 confronte l'export JMerise à cette grille et au SQL.

Statut initial : dérivation documentaire, à confirmer par l'export MLD de JMerise. Le MLD ci-dessous applique les règles Merise standard au MCD `docs/jmerise/RCS41_MCD_RoboCare.mcd` (JMerise 0.6.3), tel qu'il apparaît dans l'export `RCS41_MCD_RoboCare.png`. Il sert de grille de contrôle pour l'export « Générer le MLD » de JMerise : chaque ligne doit s'y retrouver à l'identique.

## 0. Contrôle préalable `commit` / `commit_sha` (revue Ayoub du 26/11)

Le binaire `.mcd` contient l'attribut `commit_sha` dans `EXPERIMENT_RUN` (chaîne `commit_sha` présente, aucune chaîne `commit` seule). L'export PNG affiche aussi `commit_sha VARCHAR(40)`. La présence du nom canonique est rapportée par cette revue ; elle ne valide ni le code interne de l'entité, ni les associations/cardinalités sérialisées. L'export MLD réellement généré reste requis (réserve Elias du 27/11).

## 1. Règles de passage appliquées

1. Chaque entité devient une table, et son identifiant devient la clé primaire.
2. Une association binaire (x,n)–(x,1) devient une clé étrangère du côté (x,1). Elle est `NOT NULL` si le minimum vaut 1, et nullable s'il vaut 0.
3. Les attributs portés par une association (x,n)–(0,1) migrent vers la table côté (0,1).
4. Une identification relative (cardinalité entre parenthèses côté entité faible) fait entrer la clé étrangère dans la clé primaire.

## 2. MLD dérivé

Notation : clé primaire en **gras**, clé étrangère préfixée par `#`.

| Table | Colonnes | Association d'origine |
|---|---|---|
| SOURCE_DONNEES | **id_source**, nom, url, licence, categorie, date_verif | — |
| LOT_IMPORT | **id_lot**, #id_source, fichier, sha256, nb_lignes, nb_acceptees, nb_rejetees, nb_doublons, importe_le | FOURNIT (0,n)–(1,1) |
| EQUIPEMENT | **id_equipement**, type, modele, site, criticite, etat, est_fictif | — |
| OBSERVATION | **id_observation**, #id_equipement, #id_lot, cle_source, air_temp_k, process_temp_k, rpm, torque_nm, tool_wear_min, label, label_origine | MESURE (0,n)–(1,1), CONTIENT (0,n)–(1,1) |
| UTILISATEUR | **id_utilisateur**, pseudonyme, role | — |
| ANALYSE_MODELE | **id_analyse**, #id_observation, model_version, score, seuil, cree_le | SCORE (0,n)–(1,1) |
| ALERTE | **id_alerte**, #id_analyse, #id_equipement, #id_utilisateur (nullable), gravite, statut, decide_le, commentaire, cree_le | PRODUIT (0,1)–(1,1), CONCERNE (0,n)–(1,1), DECIDE (0,n)–(0,1) avec ses attributs |
| INTERVENTION | **id_intervention**, #id_alerte (nullable), #id_equipement, #id_utilisateur, statut, compte_rendu, cree_le | OUVRE (0,n)–(0,1), CIBLE (0,n)–(1,1), RESPONSABLE (0,n)–(1,1) |
| AUDIT | **id_audit**, acteur, evenement, cible, horodatage | — |
| EXPERIMENT_RUN | **id_run**, jalon, config, seed, materiel, commit_sha, cree_le | — |
| EXPERIMENT_METRIC | **#id_run, nom, split**, valeur, unite | EVALUE (1,n)–((1,1)) identification relative |

## 3. Comparaison au SQL canonique `sql/001_init_schema.sql`

| Table | Clés et FK du MLD dérivé | SQL canonique | Verdict |
|---|---|---|---|
| source_donnees | PK id_source | `id TEXT PRIMARY KEY` | Conforme (renommage `id_source` → `id`) |
| lot_import | FK id_source NOT NULL | `source_id NOT NULL REFERENCES source_donnees` + `sha256 UNIQUE` | Conforme ; l'unicité de `sha256` (idempotence) est une contrainte physique en plus |
| equipement | PK id_equipement | `id TEXT PRIMARY KEY`, `CHECK criticite`, `est_fictif DEFAULT 1` | Conforme ; les domaines sont des CHECK physiques |
| observation | FK id_equipement, id_lot NOT NULL | les deux FK NOT NULL + `UNIQUE(equipement_id, cle_source)` | Conforme ; la déduplication logique est une contrainte physique en plus |
| utilisateur | PK id_utilisateur | `id TEXT PRIMARY KEY`, `CHECK role` | Conforme |
| analyse_modele | FK id_observation NOT NULL | FK NOT NULL + `UNIQUE(observation_id, model_version)` | Conforme ; l'unicité par version de modèle est un ajout physique |
| alerte | FK id_analyse NOT NULL (côté 1,1) et unique (côté 0,1) ; FK id_equipement NOT NULL ; FK utilisateur nullable + decide_le, commentaire | `analyse_id NOT NULL UNIQUE`, `equipement_id NOT NULL`, `decide_par` nullable, `decide_le`, `commentaire` | Conforme. La règle « décision terminale = acteur + date » est un CHECK SQL ; la cohérence alerte/observation sur l'équipement est assurée par 4 triggers |
| intervention | FK id_alerte nullable, id_equipement NOT NULL, id_utilisateur NOT NULL | `alerte_id` nullable, `equipement_id NOT NULL`, `responsable_id NOT NULL` | Conforme |
| audit | aucune FK | aucune FK | Conforme |
| experiment_run | PK id_run, commit_sha | `id`, `commit_sha TEXT`, `CHECK jalon IN ('J1','J2')` | Conforme |
| experiment_metric | PK (id_run, nom, split) | `PRIMARY KEY (run_id, nom, split)` | Conforme |

**Bilan documentaire : 11 tables et 11 clés étrangères attendues dans le SQL, avec la même optionalité des relations.** Il ne s'agit pas encore d'une comparaison de l'export MLD JMerise ni d'une preuve d'équivalence de toutes les contraintes physiques.

## 4. Écarts conceptuel / physique (déjà documentés, conservés)

| Écart | MCD | SQL | Justification |
|---|---|---|---|
| RG10 — Run sans métrique | EVALUE (1,n) côté run | un run peut exister sans métrique ; aucun statut de run ni mécanisme SQL de clôture | 1..n à la clôture est une cible conceptuelle non implémentée en V1 |
| RG8 — Intervention | Alerte validée ou incident manuel | `alerte_id` nullable ; le SQL ne contraint pas le statut de l'alerte référencée | Le workflow applicatif impose une alerte validée ; intervention manuelle non exposée par l'API RCS-50. Ne pas présenter ces règles comme garanties SQL |
| RG7 — Habilitation du décideur | Technicien ou responsable | La FK `decide_par` peut référencer un utilisateur admin | Contrôle d'habilitation applicatif ; les accès SQL directs ne garantissent pas la règle |
| RG6 — Seuil | Alerte issue d'une analyse satisfaisant le seuil | FK unique, mais pas de contrainte score >= seuil sur alerte | Règle métier, non garantie par le DDL |
| Audit append-only | règle de gestion | aucune garantie SQL (pas de trigger anti-UPDATE/DELETE) | Convention applicative ; un trigger pourra l'imposer en v2 |
| Types | VARCHAR(n), DECIMAL, BOOLEAN, DATETIME | TEXT, REAL, INTEGER 0/1 + CHECK, TEXT ISO-8601 | Affinités de types SQLite ; les longueurs VARCHAR ne sont pas imposées par SQLite |
| Nommage | `id_<entité>` et libellés français accentués | `id`, `<table>_id`, identifiants ASCII | Convention SQL du projet ; correspondance ci-dessous |

### Correspondance des identifiants

Dans le MLD, les clés primaires `id_source`, `id_lot`, `id_equipement`, `id_observation`, `id_utilisateur`, `id_analyse`, `id_alerte`, `id_intervention`, `id_audit` et `id_run` deviennent `id` dans leur table respective. Les clés étrangères prennent les noms SQL `source_id`, `lot_id`, `equipement_id`, `observation_id`, `analyse_id`, `alerte_id`, `run_id`, `decide_par` (ALERTE) et `responsable_id` (INTERVENTION). Les libellés français `catégorie`, `nb_acceptées`, `nb_rejetées`, `importé_le`, `modèle`, `criticité`, `état`, `clé_source`, `créé_le`, `gravité`, `rôle`, `événement`, `matériel`, `unité` correspondent à leurs formes ASCII `categorie`, `nb_acceptees`, `nb_rejetees`, `importe_le`, `modele`, `criticite`, `etat`, `cle_source`, `cree_le`, `gravite`, `role`, `evenement`, `materiel`, `unite`.

## 5. Ce qui reste à faire par un humain

**Limite de l’export SQL JMerise :** le fichier produit par l’application s’interrompt avec un message demandant d’activer une version pour afficher la suite. Il ne constitue donc pas un script SQL complet. Le PNG MLD reste l’export visuel disponible ; le fragment texte est conservé séparément, sans statut d’exécutable.

1. Ouvrir le `.mcd` dans JMerise 0.6.3 ; examiner les codes internes, cardinalités sérialisées et éventuelles références au modèle de démonstration signalées par Elias le 27/11. Assainir le fichier via JMerise si nécessaire, puis lancer « Générer le MLD ». Vérifier l’export PNG contre les sections 2 et 3. Le fragment MySQL généré par JMerise est tronqué par une limitation de licence ; il est archivé sous `docs/jmerise/RCS41_MLD_RoboCare_jmerise_mysql_export_incomplet.txt`, uniquement comme trace documentaire. Ne pas l’exécuter ni le présenter comme SQL complet ; ne pas substituer un SQL rédigé à la main à cette preuve.
2. Contrôle visuel des cardinalités (Elias), à consigner ici avec la date et la version de JMerise.

## 6. Version PostgreSQL du schéma

`sql/001_init_schema.sql` est écrit pour SQLite (`AUTOINCREMENT`, `PRAGMA`, triggers `RAISE(ABORT)`) et échoue sur PostgreSQL. Le portage `sql/postgresql/001_init_schema.pg.sql` reprend la structure relationnelle V1 (11 tables, clés et noms de colonnes correspondants, contraintes physiques à comparer) avec les types PostgreSQL : identités `GENERATED ALWAYS AS IDENTITY`, `TIMESTAMPTZ`, `BOOLEAN`, `JSONB` pour `experiment_run.config`, triggers en PL/pgSQL.

```bash
createdb robocare
psql -d robocare -v ON_ERROR_STOP=1 -f sql/postgresql/001_init_schema.pg.sql
psql -d robocare -v ON_ERROR_STOP=1 -f sql/postgresql/001_smoke_test.pg.sql   # annulé par ROLLBACK
```

Vérifié sur PostgreSQL 16 : création idempotente, 11 tables, et le test de fumée refuse bien les 5 cas invalides (alerte sur un autre équipement, décision sans acteur, lot déjà importé, observation déplacée, métrique en double). Le workflow `rcs41-postgres.yml` rejoue ces étapes en CI. Le schéma cible v2 (multimodal, Bronze/Silver/Gold) reste hors du périmètre de cette PR.

## 7. Écarts entre moteurs et contrôle de parité V1 (04/12/2026)

SQLite demeure le schéma canonique du POC. PostgreSQL V1 est un portage isolé, non une migration applicative. Les différences suivantes sont intentionnellement visibles et nécessitent une décision avant migration :

| Élément | SQLite | PostgreSQL |
|---|---|---|
| Compteurs d'import | INTEGER NOT NULL sans CHECK de signe | CHECK >= 0 |
| Empreinte SHA-256 | TEXT UNIQUE sans longueur imposée | CHAR(64) UNIQUE ; ne vérifie pas à lui seul un SHA-256 hexadécimal |
| Dates | TEXT ; format ISO-8601 par convention | DATE/TIMESTAMPTZ : parsing et types natifs |
| Configuration | TEXT, convention JSON | JSONB : syntaxe JSON imposée |
| Identifiants texte PK | SQLite rowid-table peut accepter NULL pour une PK texte sans NOT NULL explicite | PK impose NOT NULL |
| Triggers de cohérence équipement | 4 triggers (INSERT/UPDATE séparés sur alerte) | 3 triggers (INSERT/UPDATE combinés sur alerte) |

Le contrôle automatisé `tools/rcs41_schema_parity.py` compare les schémas effectivement chargés : tables, colonnes, clés primaires ordonnées, FK et leur optionalité hors PK, et contraintes UNIQUE non-PK. Il ne valide ni les CHECK, ni la sémantique complète des triggers, ni les droits, ni les cardinalités du fichier JMerise. Les tests de fumée PostgreSQL et tests SQLite restent complémentaires. Exécution prévue en CI ; la revue du résultat et du MLD reste requise.

**Périmètre sources** : V1 modélise des observations AI4I (S04) ; la table source_donnees est un catalogue, pas une preuve d'ingestion multimodale. V2 et la matrice Excel → modalités → tables/objets → traitements sont distinctes et doivent s'appuyer sur le catalogue original, les droits et les décisions d'équipe. Ne pas inventer de lignes ni de couverture.

## 8. MLD généré par JMerise et comparaison au SQL (05/12/2026, Omar)

### 8.1 Correction du fichier `.mcd`

Le `.mcd` avait été construit à partir du modèle d'exemple de JMerise et en gardait les codes internes : les 11 entités avaient le code `CLIENT`, les 11 associations `PASSER PAR` et les 64 attributs `NUM`. JMerise refusait donc la conversion en MLD (codes en double). Correction appliquée (commit `fix(RCS-41)`) :

- code de chaque entité, association et attribut = son nom en majuscules (`ALERTE`, `DECIDE`, `ID_ALERTE`, ...) ;
- patte EVALUE → EXPERIMENT_METRIC marquée en identification relative, ce que la cardinalité `(1,1)` affichait déjà sans que l'indicateur interne soit positionné ;
- noms, types, positions et cardinalités inchangés.

### 8.2 Contrôle des cardinalités

Relevé des 22 pattes lues dans le fichier (mesuré) :

| Association | Patte 1 | Patte 2 | Règle |
|---|---|---|---|
| FOURNIT | SOURCE_DONNEES 0,n | LOT_IMPORT 1,1 | RG1 |
| CONTIENT | LOT_IMPORT 0,n | OBSERVATION 1,1 | RG3 |
| MESURE | EQUIPEMENT 0,n | OBSERVATION 1,1 | RG4 |
| SCORE | OBSERVATION 0,n | ANALYSE_MODELE 1,1 | RG5 |
| PRODUIT | ANALYSE_MODELE 0,1 | ALERTE 1,1 | RG6 |
| CONCERNE | EQUIPEMENT 0,n | ALERTE 1,1 | RG6b |
| DECIDE (decide_le, commentaire) | UTILISATEUR 0,n | ALERTE 0,1 | RG7 |
| OUVRE | ALERTE 0,n | INTERVENTION 0,1 | RG8 |
| RESPONSABLE | UTILISATEUR 0,n | INTERVENTION 1,1 | RG8 |
| CIBLE | EQUIPEMENT 0,n | INTERVENTION 1,1 | RG8 |
| EVALUE | EXPERIMENT_RUN 1,n | EXPERIMENT_METRIC (1,1) relatif | RG10 |

Les 22 cardinalités sont conformes aux règles RG1 à RG10 ; aucune n'a été modifiée. La validation indépendante reste à faire par Elias.

### 8.3 Génération dans JMerise

JMerise 0.6.3 (version étudiante), MCD ouvert depuis `docs/jmerise/RCS41_MCD_RoboCare.mcd` :

1. Merise > Vérifier le MCD : **« le MCD est Correct »** ;
2. Merise > Convertir le MCD (F9) : MLD et script SQL générés ;
3. export image du MLD.

Fichiers produits :

| Fichier | Contenu |
|---|---|
| `docs/jmerise/RCS41_MLD_RoboCare.png` | export image JMerise (8 tables sur 11 : la version étudiante coupe l'image à 1200 × 1200 px) |
| `docs/jmerise/RCS41_MLD_RoboCare_suite_audit.jpg` | capture d'écran de la table AUDIT dans la fenêtre MLD |
| `docs/jmerise/RCS41_MLD_RoboCare_suite_experiment.jpg` | capture d'écran de EXPERIMENT_RUN et EXPERIMENT_METRIC dans la fenêtre MLD |
| `docs/jmerise/RCS41_MLD_RoboCare_jmerise_mysql.sql` | script SQL généré par JMerise (dialecte MySQL par défaut), **tronqué par la version étudiante après la 6e table** |

### 8.4 MLD généré comparé à la grille (section 2)

| Table générée | Clé primaire | Clés étrangères générées | Conforme à la section 2 |
|---|---|---|---|
| SOURCE_DONNEES | id_source | — | Oui |
| LOT_IMPORT | id_lot | id_source | Oui |
| OBSERVATION | id_observation | id_lot, id_equipement | Oui |
| EQUIPEMENT | id_equipement | — | Oui |
| ANALYSE_MODELE | id_analyse | id_observation | Oui |
| ALERTE | id_alerte | id_analyse, id_equipement, id_utilisateur ; decide_le et commentaire migrés depuis DECIDE | Oui |
| UTILISATEUR | id_utilisateur | — | Oui |
| INTERVENTION | id_intervention | id_alerte, id_utilisateur, id_equipement | Oui |
| AUDIT | id_audit | — | Oui |
| EXPERIMENT_RUN | id_run | — | Oui |
| EXPERIMENT_METRIC | (id_run, nom, split) | id_run (dans la clé) | Oui |

Bilan mesuré : **11 tables et 11 clés étrangères** dans le MLD JMerise, identiques à la grille documentaire.

### 8.5 MLD généré comparé au SQL SQLite et PostgreSQL

| Contrôle | MLD JMerise | `sql/001_init_schema.sql` (SQLite) | `sql/postgresql/001_init_schema.pg.sql` |
|---|---|---|---|
| Nombre de tables | 11 | 11 | 11 |
| Nombre de clés étrangères | 11 | 11 | 11 |
| Clé composée EXPERIMENT_METRIC | (id_run, nom, split) | `PRIMARY KEY (run_id, nom, split)` | idem |
| ALERTE → ANALYSE_MODELE | FK id_analyse | `analyse_id NOT NULL UNIQUE` | idem |
| ALERTE → UTILISATEUR (DECIDE 0,1) | FK id_utilisateur | `decide_par` nullable | idem |
| INTERVENTION → ALERTE (OUVRE 0,1) | FK id_alerte | `alerte_id` nullable | idem |
| LOT_IMPORT → SOURCE_DONNEES | `id_source ... NOT NULL` (lu dans le SQL JMerise) | `source_id NOT NULL` | idem |

Correspondance des noms : voir section 4 (`id_<entité>` → `id`, FK `id_<entité>` → `<entité>_id`, `id_utilisateur` → `decide_par` dans ALERTE et `responsable_id` dans INTERVENTION). La parité SQLite / PostgreSQL elle-même est contrôlée par `tools/rcs41_schema_parity.py` (section 7).

Ajouts physiques présents dans le SQL mais absents du MLD, attendus car hors du formalisme Merise : `UNIQUE(sha256)`, `UNIQUE(equipement_id, cle_source)`, `UNIQUE(observation_id, model_version)`, `UNIQUE(analyse_id)`, CHECK de domaines, triggers de cohérence équipement. Écarts conceptuels déjà listés en section 4 (RG6, RG7, RG8, RG10, audit append-only) : inchangés.

### 8.6 Limites

- L'optionalité (NOT NULL) des FK n'apparaît pas sur l'image du MLD, et le script SQL JMerise est coupé après LOT_IMPORT : pour ALERTE et INTERVENTION, la nullabilité est déduite des cardinalités 0,1 (règle 2 de la section 1), pas lue dans un export JMerise.
- Le script JMerise est en dialecte MySQL (`ENGINE=InnoDB`, `TINYINT(1)`) : il sert de preuve de génération, pas de schéma à exécuter.
- À faire par Elias : contrôle visuel indépendant des cardinalités et du MLD dans JMerise, sur le HEAD courant.

## 8.7 Revue documentaire des critères RCS-42 (09/12/2026)

Aminata a effectué la revue documentaire sur le HEAD `7ee245562d26581536f2631e3b3eec9d2650dbfc` (revue GitHub du 09/12/2026) :

- **Confirmé** : la documentation décrit la génération du MLD dans JMerise 0.6.3, le relevé des 22 cardinalités et la comparaison avec le SQL canonique.
- **Confirmé** : la matrice distingue les garanties SQL testées des règles métier/applicatives ou non implémentées (RG6 à RG10 et audit append-only).
- **Confirmé** : les 27 workflows associés au HEAD sont réussis.
- **Réserves maintenues** : l'image du MLD est limitée à 8 tables sur 11 par la version étudiante ; les captures AUDIT et EXPERIMENT_* complètent la preuve. Le SQL MySQL exporté est tronqué après la 6e table. Les 11 tables, 11 FK et la clé composée sont donc documentées à partir du MLD, des captures et de la comparaison, et non démontrées intégralement par le script SQL.
- **Validation non revendiquée** : Aminata ne certifie pas l'ouverture du binaire ni l'inspection visuelle indépendante des 22 cardinalités dans JMerise.

**Statut** : revue documentaire Aminata terminée avec réserves explicites ; revue visuelle indépendante d'Elias toujours attendue. La revue d'Aminata est un commentaire, pas une approbation finale. Ne pas fusionner la PR #18 ni clôturer RCS-42 avant la confirmation visuelle d'Elias et la dernière vérification des preuves sur le HEAD courant.


## 8.8 Grille de vérification visuelle Elias — à renseigner sur le HEAD contrôlé

Cette grille transforme le contrôle visuel attendu en points vérifiables. Elle décrit les résultats attendus à comparer dans JMerise ; **elle ne constitue pas une preuve que l'inspection visuelle a déjà été réalisée**.

| # | Association | Patte côté entité A | Patte côté entité B | Contrôle du MLD / SQL attendu |
|---:|---|---|---|---|
| 1 | FOURNIT | SOURCE_DONNEES 0,n | LOT_IMPORT 1,1 | `lot_import.source_id` NOT NULL |
| 2 | CONTIENT | LOT_IMPORT 0,n | OBSERVATION 1,1 | `observation.lot_id` NOT NULL |
| 3 | MESURE | EQUIPEMENT 0,n | OBSERVATION 1,1 | `observation.equipement_id` NOT NULL |
| 4 | SCORE | OBSERVATION 0,n | ANALYSE_MODELE 1,1 | `analyse_modele.observation_id` NOT NULL |
| 5 | PRODUIT | ANALYSE_MODELE 0,1 | ALERTE 1,1 | `alerte.analyse_id` NOT NULL et UNIQUE |
| 6 | CONCERNE | EQUIPEMENT 0,n | ALERTE 1,1 | `alerte.equipement_id` NOT NULL |
| 7 | DECIDE | UTILISATEUR 0,n | ALERTE 0,1 | `alerte.decide_par` nullable ; `decide_le` et `commentaire` migrés |
| 8 | OUVRE | ALERTE 0,n | INTERVENTION 0,1 | `intervention.alerte_id` nullable |
| 9 | RESPONSABLE | UTILISATEUR 0,n | INTERVENTION 1,1 | `intervention.responsable_id` NOT NULL |
| 10 | CIBLE | EQUIPEMENT 0,n | INTERVENTION 1,1 | `intervention.equipement_id` NOT NULL |
| 11 | EVALUE | EXPERIMENT_RUN 1,n | EXPERIMENT_METRIC (1,1) relatif | `experiment_metric.run_id` NOT NULL et inclus dans PK (`run_id, nom, split`) |

### Cases de contrôle à compléter après ouverture de JMerise

- [ ] Le fichier `.mcd` s'ouvre sans erreur dans JMerise 0.6.3 ; les 11 entités et 11 associations sont présentes.
- [ ] Les 22 pattes ci-dessus correspondent aux cardinalités affichées, sans inversion de côté ni cardinalité manquante.
- [ ] DECIDE et OUVRE sont bien facultatives du côté ALERTE / INTERVENTION indiqué (minimum 0) ; RESPONSABLE et CIBLE sont obligatoires du côté INTERVENTION.
- [ ] EVALUE conserve l'identification relative de EXPERIMENT_METRIC ; la PK composée est bien (`id_run, nom, split`).
- [ ] Le MLD généré comporte les 11 tables et les 11 FK attendues ; les captures complémentaires couvrent les tables non visibles sur l'image tronquée.
- [ ] Les FK facultatives/obligatoires concordent avec les colonnes SQL décrites ci-dessus et dans la section 8.5.
- [ ] Les écarts métier/physiques RG6, RG7, RG8, RG10 et audit append-only restent présentés comme tels, sans les attribuer à des garanties du MLD.

**Preuves à joindre pour lever la réserve :** capture de JMerise avec le MCD ouvert et lisible (toutes les associations/cardinalités, éventuellement plusieurs vues), capture(s) de la fenêtre MLD montrant les 11 tables et les clés, version JMerise affichée, et SHA du commit examiné. Ajouter les fichiers dans `docs/jmerise/`, puis renseigner ici la date, le SHA, le résultat de chaque case et le nom des captures. Tant que ces éléments ne sont pas joints et vérifiés, la revue visuelle reste en attente.


## 8.9 Contrôle visuel indépendant des exports MCD / MLD (09/12/2026)

Contrôle réalisé sur les artefacts graphiques versionnés au HEAD `99a61e53c9ba73f7aa5579ed5f8bab58e5552547` (sans prétendre avoir relancé l'application JMerise sur le poste de revue).

### MCD — export PNG

L'export `RCS41_MCD_RoboCare.png` a été inspecté visuellement. Les 11 entités et les 11 associations attendues sont visibles. Les cardinalités lues sur les deux extrémités correspondent à la matrice §8.2 :

- FOURNIT : SOURCE_DONNEES (0,n) — LOT_IMPORT (1,1) ;
- CONTIENT : LOT_IMPORT (0,n) — OBSERVATION (1,1) ;
- MESURE : EQUIPEMENT (0,n) — OBSERVATION (1,1) ;
- SCORE : OBSERVATION (0,n) — ANALYSE_MODELE (1,1) ;
- PRODUIT : ANALYSE_MODELE (0,1) — ALERTE (1,1) ;
- CONCERNE : EQUIPEMENT (0,n) — ALERTE (1,1) ;
- DECIDE : UTILISATEUR (0,n) — ALERTE (0,1), avec decide_le et commentaire portés par l'association ;
- OUVRE : ALERTE (0,n) — INTERVENTION (0,1) ;
- RESPONSABLE : UTILISATEUR (0,n) — INTERVENTION (1,1) ;
- CIBLE : EQUIPEMENT (0,n) — INTERVENTION (1,1) ;
- EVALUE : EXPERIMENT_RUN (1,n) — EXPERIMENT_METRIC ((1,1) relatif).

Aucune inversion de côté ni cardinalité contradictoire n'a été relevée sur l'export. L'identification relative d'EXPERIMENT_METRIC est cohérente avec sa clé composée visible dans le MLD.

### MLD — export et vues complémentaires

L'image principale du MLD montre 8 tables ; les deux vues complémentaires montrent AUDIT (1 table) et EXPERIMENT_RUN / EXPERIMENT_METRIC (2 tables). Le total visuellement recoupé est donc de 11 tables. Les clés étrangères visibles se décomposent ainsi : LOT_IMPORT (1), OBSERVATION (2), ANALYSE_MODELE (1), ALERTE (3), INTERVENTION (3), EXPERIMENT_METRIC (1), soit 11 FK. Les attributs decide_le et commentaire sont bien reportés dans ALERTE ; la clé de EXPERIMENT_METRIC est composée de id_run, nom et split.

### Concordance avec le SQL canonique

La lecture de `sql/001_init_schema.sql` confirme les FK obligatoires pour LOT_IMPORT, OBSERVATION, ANALYSE_MODELE, ALERTE.analyse_id, ALERTE.equipement_id, INTERVENTION.equipement_id, INTERVENTION.responsable_id et EXPERIMENT_METRIC.run_id. Les deux relations facultatives sont bien représentées par des colonnes nullable : `alerte.decide_par` (DECIDE 0,1) et `intervention.alerte_id` (OUVRE 0,1). `alerte.analyse_id` est en outre UNIQUE, ce qui traduit la borne maximale 1 du côté ALERTE. La PK SQL d'EXPERIMENT_METRIC est `(run_id, nom, split)`.

### Résultat et limite résiduelle

**Contrôle visuel des exports PNG : conforme sur les 11 associations / 22 cardinalités, les 11 tables / 11 FK, les deux optionalités et l'identification relative.**

Cette revue porte sur les exports PNG/JPG et sur le DDL SQLite versionné. Elle ne constitue pas une nouvelle ouverture du binaire `.mcd` dans JMerise 0.6.3, ni une nouvelle génération du MLD depuis ce binaire. La preuve d'ouverture du binaire et l'affichage de la version JMerise sur une capture restent donc à joindre par un opérateur disposant de l'application. La réserve est circonscrite à cette manipulation reproductible ; elle ne remet pas en cause les constats visuels effectués sur les exports présents.

## 8.10 Preuve d'ouverture du `.mcd` dans JMerise (10/12/2026, Omar)

Capture prise par Omar sur son poste le 10/12/2026, avec `docs/jmerise/RCS41_MCD_RoboCare.mcd` (SHA-256 `6d83ef34328d563baa7d8cec778cf199d8a52c2b887c3a3661c96a01d37427a2`, inchangé depuis le HEAD `fdd3e24`) ouvert dans JMerise.

| Fichier | SHA-256 | Ce que la capture montre |
|---|---|---|
| `docs/jmerise/RCS41_MCD_ouverture_JMerise_vue1_2026-12-10.png` | `bee2baea8e5e6fc4eab093f1d1b7201b0183d9d3cb91b8546903493ae0abfe5a` | Fichier `RCS41_MCD_RoboCare.mcd` ouvert sans erreur ; arbre du projet avec nœuds SQL, XML, MCD (Entités, Relation) et MLD ; vue partielle : SOURCE_DONNEES, LOT_IMPORT, EQUIPEMENT, début d'OBSERVATION et d'ANALYSE, associations FOURNIT (0,n / 1,1), CONTIENT (0,n / 1,1), MESURE (0,n / 1,1) |
| `docs/jmerise/RCS41_JMerise_a_propos_version_2026-12-10.png` | `db50dbc8036fb9eb496542023dc7a99b2007a5eb48e7ac9cb9e6e0cd303fce3f` | Fenêtre « A propos » de JMerise sur le même poste : **version 0.6.3**, édition ÉTUDIANT, mise à jour du 02/05/2026 |

Statut des cases de la grille §8.8 :
- Ouverture sans erreur du `.mcd` dans JMerise : **constatée** sur la capture.
- Présence et lisibilité des 11 entités / 11 associations / 22 cardinalités : déjà **vérifiées par Elias en §8.9** sur l'export complet `docs/jmerise/RCS41_MCD_RoboCare.png` ; la vue 1 confirme que le binaire ouvert correspond à cet export (mêmes entités, associations et cardinalités sur la zone visible).
- Version JMerise 0.6.3 affichée : **constatée** (capture « A propos »).

Ces deux captures couvrent les deux éléments que la §8.9 laissait en suspens (ouverture effective du binaire `.mcd` et version affichée). Il reste la confirmation d'Elias sur ce HEAD et l'approbation humaine indépendante (RCS-48).
