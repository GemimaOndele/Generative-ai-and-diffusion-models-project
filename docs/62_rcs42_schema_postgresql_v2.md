# RCS-42 (complément TP08) — schéma PostgreSQL v2 multimodal

Pilote : Omar · statut : **proposition à valider par l'équipe** (binôme Ayoub, relecture Aminata). Elle ne remplace pas le schéma canonique `sql/001_init_schema.sql` (SQLite, PR #19) ni son portage PostgreSQL de la PR #18. Elle prépare la cible décidée le 24/11 : PostgreSQL + JSONB, stockage objet (Azurite en local, Azure Blob ensuite), organisation Bronze/Silver/Gold.

Fichiers :

| Fichier | Rôle |
|---|---|
| `sql/postgresql/v2/001_schema_v2.pg.sql` | DDL PostgreSQL 16 : 6 schémas, 31 tables, 4 types énumérés, 12 fonctions (11 de trigger, 1 utilitaire) |
| `sql/postgresql/v2/001_smoke_test_v2.pg.sql` | Parcours fictif INC-001 / RESP-001 de bout en bout, 41 refus vérifiés par SQLSTATE, contrôles de l'audit HITL |
| `sql/postgresql/v2/002_roles_v2.pg.sql` | Rôle partagé `rcs_app` sans propriété (SELECT/INSERT, UPDATE limité aux colonnes de suivi, **ni INSERT sur `gold.decision` ni sur `gold.audit`**) et groupe `rcs_decideur` des rôles nominatifs |
| `sql/postgresql/v2/002_privileges_test_v2.pg.sql` | 17 refus attendus (42501, usurpation `RCS_IDENTITE_NON_PROUVEE`, gardes RCS_*) et parcours nominatif escalade → validation → clôture |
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

Chaque refus du test de fumée est vérifié par son **SQLSTATE** (23514 CHECK, 23505 UNIQUE, P0001 trigger) et, pour les triggers, par son code `RCS_*` dans le message. Une erreur d'une autre nature fait échouer le test : elle ne peut donc pas être comptée comme preuve d'un garde-fou. Total : 41 refus ciblés, plus des contrôles positifs (parcours, suivi d'intervention, demande de pièce, clôture).

| Règle | Mise en œuvre | Test de fumée |
|---|---|---|
| Rouge ⇒ bloquant, vert ⇒ non bloquant | CHECK sur `silver.etiquette`, `gold.etat_equipement`, `ref.scenario` | 3 refus (23514) |
| Gris ⇔ aucune analyse | CHECK `(etat = 'gris') = (analyse_id IS NULL)` sur `gold.etat_equipement` : un état coloré exige une analyse, un état gris n'en porte jamais | 2 refus (23514) |
| Bronze immuable | triggers UPDATE/DELETE et **TRUNCATE** sur `bronze.lot_import`, `bronze.objet_media` | 3 refus |
| Import idempotent ; fenêtre datée ou ordonnée | `lot_import.sha256 UNIQUE` ; CHECK `debut_utc` ou `index_sequence` | 2 refus |
| Même équipement de bout en bout | triggers `observation_meme_equipement` (canal ↔ fenêtre), `etat_meme_equipement` (analyse → observation → canal), `intervention_controlee` (alerte → état) | 3 refus `RCS_EQUIPEMENT_INCOHERENT` |
| Alerte seulement sur anomalie | trigger `alerte_sur_anomalie` : état orange ou rouge, création au statut `ouverte` | 1 refus |
| Parcours de décision HITL | `decision_controlee` (rôle, alerte encore ouverte), `decision_tracee` (audit, statut), `alerte_statut_controle` : `validee`/`rejetee` exigent une décision `valider`/`rejeter` existante, sans aucun paramètre de session | 7 refus + 2 contrôles positifs |
| Intervention sur alerte validée (RG8) | `intervention_controlee` : alerte validée à la création, puis `alerte_id` et `equipement_id` **figés** à la mise à jour | 2 refus `RCS_ALERTE_NON_VALIDEE` (ouverte, rejetée), 3 refus `RCS_INTERVENTION_FIGEE` |
| Décisions, états et audit en ajout seul | triggers `*_append_only` et `*_no_truncate` | 4 refus `RCS_APPEND_ONLY` |
| Achats : rôles, pas d'auto-approbation, commande sur demande approuvée, objet exclusif | CHECK `approuve_par <> demandeur_id`, CHECK pièce **xor** équipement, `demande_controlee`, `commande_controlee` | 8 refus |
| Montant ND ⇔ absent | CHECK `(statut = 'ND') = (montant_eur IS NULL)` sur `gold.cout` et `achats.commande` | 3 refus (23514) |

### Parcours de décision

1. Une alerte naît `ouverte` d'un état orange ou rouge.
2. `surveiller` ou `escalader` : `biomedical_technician` ou `biomedical_manager`. L'alerte **reste ouverte** et la décision est tracée.
3. `valider` ou `rejeter` : `biomedical_manager` uniquement. Le statut passe à `validee` ou `rejetee` par le trigger, et toute décision ultérieure est refusée (`RCS_DECISION_TERMINEE`).
4. Une intervention liée à une alerte exige `validee` et le même équipement. Son alerte et son équipement ne changent plus ensuite ; seul le suivi (statut, date, compte rendu) évolue. Une intervention préventive reste possible sans alerte.
5. `close` est possible uniquement depuis `validee` ou `rejetee`, et la clôture est tracée dans `gold.audit`.

### Rôles : correspondance avec le MVP (#53)

`ref.utilisateur.role` reprend **exactement** les 9 codes de `src/rcs/access_policy.py` (#53). Le schéma n'accorde aucun droit supplémentaire : il ne fait que refuser ce que la politique du MVP ne permet pas.

| Rôle MVP | Droits SQL v2 |
|---|---|
| `biomedical_technician` | surveiller / escalader ; demande d'achat |
| `biomedical_manager` | valider / rejeter, surveiller / escalader ; demande et approbation d'achat |
| `finance` | approbation d'achat |
| `procurement` | demande d'achat ; la commande est un contrôle applicatif, car l'acteur de `achats.commande` n'est pas stocké |
| `clinical_staff`, `operator`, `midwife`, `supplier`, `it_admin` | aucune décision ni demande en SQL |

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

- **Mesuré** (08/12/2026, PostgreSQL 16.15 local, base vide) : `psql -v ON_ERROR_STOP=1 -f sql/postgresql/v2/001_schema_v2.pg.sql -f sql/postgresql/v2/001_smoke_test_v2.pg.sql` affiche « OK : parcours escalade -> validation -> intervention, 2 décisions tracées », « OK : 41 refus attendus obtenus, chacun avec son SQLSTATE et son code » et « OK : clôture après validation tracée », puis `002_roles_v2` (deux fois) et `002_privileges_test_v2` affichent « OK : 17 refus de privilège, d'identité ou de garde obtenus » et « OK : escalade (tech-1) -> validation (resp-1) -> clôture (rcs_app), audit écrit par les triggers ». Le schéma compte 31 tables, et la CI refait le même contrôle.
- Données du test **entièrement fictives** (INC-001, RESP-001, SYN-01). Aucune donnée patient, aucun secret, aucun accès réel ni commande vers une machine.
- Volumétrie, performances et coût de stockage : **ND**, faute de jeu réaliste chargé.
- Le script n'est pas rejouable sur une base existante : les types et schémas sont créés sans `IF NOT EXISTS`. Une migration versionnée sera écrite après validation.
- **Statut : cible expérimentale.** Pas de migration du MVP, et aucune prétention de sécurité de production.

## 6. Limites de sécurité, privilèges et rétention

- Les triggers sont des **garde-fous de cohérence**. Ils ne protègent pas contre le propriétaire des tables ni contre un superutilisateur (`ALTER TABLE … DISABLE TRIGGER`). Le statut d'une alerte ne dépend d'aucun paramètre de session : passer à `validee` ou `rejetee` exige une décision correspondante en base, insérée par un rôle habilité.
- Le durcissement est **livré et testé** dans `002_roles_v2.pg.sql` et `002_privileges_test_v2.pg.sql`. Les migrations sont faites par le rôle propriétaire.
  - **Rôle partagé `rcs_app`** (pool de l'API) : SELECT et INSERT, UPDATE seulement sur les colonnes de suivi. Il n'a **aucun** INSERT sur `gold.decision` ni sur `gold.audit`, et aucun UPDATE/DELETE/TRUNCATE sur décisions, audit, états et bronze.
  - **Audit** : il n'est écrit que par les triggers `SECURITY DEFINER` (`tracer_decision`, `tracer_cloture`). Aucun rôle applicatif ne peut y insérer de ligne, donc pas de fausse trace possible.
  - **Identité du décideur** : chaque personne habilitée a son propre rôle PostgreSQL, membre de `rcs_decideur` et relié à `ref.utilisateur.role_db`. Hors propriétaire, une décision est refusée si `decide_par` ne correspond pas au rôle de la session (`RCS_IDENTITE_NON_PROUVEE`). Le rôle partagé ne peut donc pas valider au nom d'un responsable, et un technicien ne peut pas se faire passer pour un responsable.
- **Ce que la base prouve et ce qu'elle ne prouve pas** : elle prouve que la décision vient du rôle PostgreSQL de la session. Elle ne prouve l'identité humaine que si ce rôle est authentifié pour cette personne seule (connexion propre ou passerelle de confiance), et si `rcs_app` n'est **pas** membre des rôles nominatifs. Avec un pool unique sans rôles nominatifs, l'API ne peut tout simplement pas écrire de décision : c'est voulu. L'authentification elle-même reste hors du périmètre de ce POC.
- Ce n'est pas une sécurité de production : il manque l'authentification, la RLS par site, le chiffrement et la sauvegarde. La cible reste **expérimentale**.
- L'habilitation fine (qui commande, qui livre) reste **applicative** (#53, `access_policy.py`). Le SQL ne double que les règles qui portent sur des colonnes présentes en base.
- **Rétention** : `rag.segment.texte`, `rag.question.texte`, `rag.reponse.texte`, `bronze.objet_media.meta` et `silver.observation.meta` peuvent contenir du texte libre. Ils ne doivent recevoir ni PHI/PII ni contenu hospitalier brut non autorisé. Une durée de conservation et une purge (hors Bronze, qui est immuable : on supprime par lot entier après décision tracée) restent **à définir** avec Aminata.
- À trancher en équipe : reprise des tables d'expérimentation, pgvector, partitionnement de `silver.mesure`, MCD v2 dans JMerise.
