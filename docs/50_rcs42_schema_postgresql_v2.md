# RCS-42 (complément TP08) — schéma PostgreSQL v2 multimodal

Pilote : Omar · statut : **proposition à valider par l'équipe** (binôme Ayoub, relecture Aminata). Elle ne remplace pas le schéma canonique `sql/001_init_schema.sql` (SQLite, PR #19) ni son portage PostgreSQL de la PR #18. Elle prépare la cible décidée le 24/11 : PostgreSQL + JSONB, stockage objet (Azurite en local, Azure Blob ensuite), organisation Bronze/Silver/Gold.

Fichiers :

| Fichier | Rôle |
|---|---|
| `sql/postgresql/v2/001_schema_v2.pg.sql` | DDL PostgreSQL 16 : 6 schémas, 31 tables, 4 types énumérés, 4 fonctions de garde |
| `sql/postgresql/v2/001_smoke_test_v2.pg.sql` | Scénario fictif INC-001 (incubateur) de bout en bout, 14 refus attendus, contrôle de l'audit HITL |
| `tests/test_rcs42_postgres_v2.py` | Contrôles statiques (tables, couleurs, gardes HITL, absence de secret) |
| `.github/workflows/rcs42-postgres-v2.yml` | Chargement réel dans `postgres:16` et test de fumée |

## 1. Deux notions à ne pas confondre

- **Médaillon** (Bronze → Silver → Gold) : degré de traitement de la donnée. Bronze est brut et immuable, Silver validé et normalisé, Gold contient les résultats (analyses, états, décisions).
- **Couleur d'état** (`ref.etat_couleur`) : état métier d'un équipement, stocké en Gold.
  - `vert` : fonctionnement normal.
  - `orange` : anomalie non bloquante, le technicien vérifie (exemple : poussière sur un filtre).
  - `rouge` : anomalie critique, toujours `bloquant = TRUE` (contrainte CHECK).
  - `gris` : données absentes. C'est le seul état autorisé sans analyse de modèle (contrainte CHECK).

## 2. Tables par schéma

| Schéma | Tables | Notes |
|---|---|---|
| `ref` | `ref.famille_equipement`, `ref.equipement`, `ref.canal`, `ref.source_donnees`, `ref.utilisateur`, `ref.scenario` | Parc multi-familles (respirateurs, incubateurs…), sans figer de famille unique (RCS-19 / DEC-02). `source_donnees.nature` distingue `synthetique`, `substitut_industriel`, `banc_essai`, `fantome` et `reel`. |
| `bronze` | `bronze.lot_import`, `bronze.objet_media` | Seules les métadonnées et l'empreinte SHA-256 sont en base ; le fichier reste dans le stockage objet. Immuable (triggers). |
| `silver` | `silver.fenetre`, `silver.observation`, `silver.mesure`, `silver.message_sequence`, `silver.etiquette` | Toutes modalités (capteur, séquence de messages, image, audio…). Une fenêtre sans temps réel (AI4I) utilise `index_sequence`. |
| `gold` | `gold.model_version`, `gold.analyse`, `gold.etat_equipement`, `gold.alerte`, `gold.decision`, `gold.recommandation`, `gold.intervention`, `gold.cout`, `gold.audit` | Historique de couleur et décisions en ajout seul. Un coût sans montant doit porter le statut `ND`. |
| `rag` | `rag.document`, `rag.segment`, `rag.question`, `rag.reponse`, `rag.citation` | Assistant technicien (J2). La colonne `embedding vector(384)` n'est ajoutée avec pgvector que si le benchmark le justifie. |
| `achats` | `achats.fournisseur`, `achats.piece`, `achats.demande`, `achats.commande` | Prototype **simulé**, aucune commande réelle. Montants `ND` tant qu'ils ne sont pas mesurés. |

## 3. Garde-fous

| Règle | Mise en œuvre | Vérifiée par le test de fumée |
|---|---|---|
| Bronze immuable | triggers `objet_media_immuable`, `lot_import_immuable` | refus d'UPDATE et de DELETE |
| Import idempotent | `bronze.lot_import.sha256 UNIQUE` | refus du doublon |
| Rouge ⇒ bloquant, vert ⇒ non bloquant | CHECK sur `silver.etiquette`, `gold.etat_equipement`, `ref.scenario` | 2 refus |
| Couleur non grise ⇒ analyse obligatoire | CHECK `etat = 'gris' OR analyse_id IS NOT NULL` | 1 refus |
| Décision humaine (HITL) tracée | trigger `decision_tracee` → `gold.audit`, mise à jour de `gold.alerte.statut` | audit présent, statut inchangé pour `escalader` |
| Décisions, états et audit en ajout seul | triggers `*_append_only` | 3 refus |
| Pas d'auto-approbation d'achat | CHECK `approuve_par <> demandeur_id` | 1 refus |
| Demande cohérente | pièce ⇒ `piece_id`, équipement ⇒ `famille_id`, approuvée ⇒ approbateur | 2 refus |
| Coût qualifié | `montant_eur` obligatoire sauf si `statut = 'ND'` | 1 refus |
| Fenêtre datée ou ordonnée | CHECK `debut_utc` ou `index_sequence` | 1 refus |

## 4. Correspondance avec le schéma v1 (11 tables)

| v1 (`sql/001_init_schema.sql`) | v2 |
|---|---|
| `source_donnees` | `ref.source_donnees` (+ nature, modalité, usage autorisé) |
| `lot_import` | `bronze.lot_import` ; les fichiers sont dans `bronze.objet_media` |
| `equipement` | `ref.famille_equipement` + `ref.equipement` + `ref.canal` |
| `observation` (colonnes AI4I figées) | `silver.observation` + `silver.mesure` au format long (toute grandeur) |
| `utilisateur` | `ref.utilisateur` (+ rôle `acheteur`) |
| `analyse_modele` | `gold.model_version` + `gold.analyse` |
| `alerte` (décision intégrée) | `gold.etat_equipement` → `gold.alerte` → `gold.decision` |
| `intervention` | `gold.intervention` (+ type préventive / corrective / remplacement) |
| `audit` | `gold.audit` (alimentée automatiquement par les décisions) |
| `experiment_run`, `experiment_metric` | **non repris** : restent dans le schéma v1 et les fichiers `experiments/results/` en attendant l'arbitrage de l'équipe |

## 5. Preuve et limites

- **Mesuré** (08/12/2026, PostgreSQL 16.15 local, base vide) : `psql -v ON_ERROR_STOP=1 -f sql/postgresql/v2/001_schema_v2.pg.sql -f sql/postgresql/v2/001_smoke_test_v2.pg.sql` affiche « OK : 14 refus attendus obtenus » et « OK : décision tracée dans gold.audit » ; 31 tables. Même contrôle dans la CI.
- Données du test **entièrement fictives** (INC-001, SYN-01). Aucune donnée patient, aucun secret.
- Volumétrie, performances et coût de stockage : **ND** (aucun jeu réaliste chargé).
- Le script n'est pas rejouable sur une base existante (types et schémas créés sans `IF NOT EXISTS`) : une migration versionnée sera écrite après validation.
- Points à trancher en équipe : reprise des tables d'expérimentation, activation de pgvector, partitionnement de `silver.mesure` par période, et MCD v2 dans JMerise (RCS-41).
