-- RoboCare Sentinel — schéma PostgreSQL v2 (PROPOSITION, à valider par l'équipe ; ne remplace pas sql/001_init_schema.sql)
-- À charger dans une base VIDE (types et schémas non recréables) : psql -v ON_ERROR_STOP=1 -f 001_schema_v2.pg.sql
-- Tickets : RCS-41 (MCD v2 multimodal) / RCS-42 (MPD PostgreSQL), complément TP08 du 24/11/2026.
-- Cible : PostgreSQL 16. Les fichiers (images, audio, logs, PDF) restent dans le stockage objet
-- (Azurite en local) ; la base ne garde que leurs métadonnées, empreintes, droits et étiquettes.
-- Médaillon = degré de traitement (bronze/silver/gold). Couleur = état machine (gold). Ce ne sont pas
-- les mêmes notions.

BEGIN;

CREATE SCHEMA IF NOT EXISTS ref;     -- référentiels : parc, sources, utilisateurs, scénarios
CREATE SCHEMA IF NOT EXISTS bronze;  -- brut immuable : lots et objets
CREATE SCHEMA IF NOT EXISTS silver;  -- validé / normalisé : observations, mesures, messages, étiquettes
CREATE SCHEMA IF NOT EXISTS gold;    -- résultats : analyses, états, alertes, décisions, recommandations
CREATE SCHEMA IF NOT EXISTS rag;     -- assistant technicien J2
CREATE SCHEMA IF NOT EXISTS achats;  -- prototype d'achats simulé (aucune commande réelle)

-- ---------------------------------------------------------------- types communs
CREATE TYPE ref.etat_couleur AS ENUM ('vert', 'orange', 'rouge', 'gris');
CREATE TYPE ref.modalite AS ENUM ('capteur', 'sequence_messages', 'image', 'audio', 'video', 'texte', 'metadonnees');
CREATE TYPE ref.nature_donnee AS ENUM ('reel', 'fantome', 'banc_essai', 'synthetique', 'substitut_industriel');
CREATE TYPE ref.statut_chiffre AS ENUM ('mesure', 'calcule', 'estime', 'ND', 'hypothetique');

-- ---------------------------------------------------------------- ref : parc et sources
CREATE TABLE ref.famille_equipement (
    id              TEXT PRIMARY KEY,                    -- ex. RESPIRATEUR, INCUBATEUR, POMPE_PERF
    libelle         TEXT NOT NULL,
    criticite_vitale BOOLEAN NOT NULL DEFAULT FALSE      -- la vie d'un patient en dépend
);

CREATE TABLE ref.equipement (
    id              TEXT PRIMARY KEY,
    famille_id      TEXT NOT NULL REFERENCES ref.famille_equipement(id),
    modele          TEXT,
    fabricant       TEXT,
    udi             TEXT,                                -- AccessGUDID si apparié
    site            TEXT,
    date_mise_service DATE,
    est_fictif      BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE ref.canal (                                 -- capteur, caméra, micro, flux de logs
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    equipement_id   TEXT NOT NULL REFERENCES ref.equipement(id),
    modalite        ref.modalite NOT NULL,
    grandeur        TEXT,                                -- temperature, debit, pression, humidite...
    unite           TEXT,                                -- °C, L/min, hPa, %
    frequence_s     NUMERIC CHECK (frequence_s IS NULL OR frequence_s > 0),
    plage_min       NUMERIC,
    plage_max       NUMERIC,
    UNIQUE (equipement_id, modalite, grandeur),
    CHECK (plage_min IS NULL OR plage_max IS NULL OR plage_min < plage_max)
);

CREATE TABLE ref.source_donnees (                        -- = catalogue Excel, onglet Sources 24-11b
    id              TEXT PRIMARY KEY,                    -- S04, D23, M01...
    nom             TEXT NOT NULL,
    url             TEXT NOT NULL,
    licence         TEXT NOT NULL,
    nature          ref.nature_donnee NOT NULL,
    modalite        ref.modalite NOT NULL,
    usage_autorise  TEXT NOT NULL,
    horodatage_reel BOOLEAN NOT NULL DEFAULT FALSE,
    date_verif      DATE NOT NULL
);

CREATE TABLE ref.utilisateur (
    id              TEXT PRIMARY KEY,
    pseudonyme      TEXT NOT NULL,
    role            TEXT NOT NULL CHECK (role IN ('technicien', 'responsable_biomedical', 'acheteur', 'admin'))
);

CREATE TABLE ref.scenario (                              -- catalogue SC-V1, SC-O2, SC-R3...
    id              TEXT PRIMARY KEY,
    etat            ref.etat_couleur NOT NULL,
    modalite        ref.modalite NOT NULL,
    famille_id      TEXT REFERENCES ref.famille_equipement(id),
    source_id       TEXT REFERENCES ref.source_donnees(id),
    nature          ref.nature_donnee NOT NULL,
    bloquant        BOOLEAN NOT NULL,
    description     TEXT NOT NULL,
    action_attendue TEXT NOT NULL,
    CHECK (NOT (etat = 'vert' AND bloquant)),
    CHECK (etat <> 'rouge' OR bloquant)
);

-- ---------------------------------------------------------------- bronze : brut immuable
CREATE TABLE bronze.lot_import (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_id       TEXT NOT NULL REFERENCES ref.source_donnees(id),
    sha256          CHAR(64) NOT NULL UNIQUE,            -- idempotence
    nb_objets       INTEGER NOT NULL CHECK (nb_objets >= 0),
    importe_le      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE bronze.objet_media (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    lot_id          BIGINT NOT NULL REFERENCES bronze.lot_import(id),
    bucket          TEXT NOT NULL,
    cle             TEXT NOT NULL,                       -- chemin dans le stockage objet
    sha256          CHAR(64) NOT NULL UNIQUE,
    type_mime       TEXT NOT NULL,                       -- text/csv, audio/wav, application/dicom...
    taille_octets   BIGINT NOT NULL CHECK (taille_octets >= 0),
    modalite        ref.modalite NOT NULL,
    meta            JSONB NOT NULL DEFAULT '{}'::jsonb,  -- en-têtes DICOM, fréquence audio...
    UNIQUE (bucket, cle)
);

-- Bronze immuable : toute correction passe par un nouveau lot.
CREATE FUNCTION bronze.interdire_modification() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'bronze est immuable : créer un nouveau lot';
END $$;
CREATE TRIGGER objet_media_immuable BEFORE UPDATE OR DELETE ON bronze.objet_media
    FOR EACH ROW EXECUTE FUNCTION bronze.interdire_modification();
CREATE TRIGGER lot_import_immuable BEFORE UPDATE OR DELETE ON bronze.lot_import
    FOR EACH ROW EXECUTE FUNCTION bronze.interdire_modification();

-- ---------------------------------------------------------------- silver : validé
CREATE TABLE silver.fenetre (                            -- période analysée (seconde, minute, heure)
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    equipement_id   TEXT NOT NULL REFERENCES ref.equipement(id),
    debut_utc       TIMESTAMPTZ,                         -- NULL si la source n'a pas de vrai temps (AI4I)
    fin_utc         TIMESTAMPTZ,
    index_sequence  BIGINT,                              -- ordre si pas de temps réel
    pas_s           NUMERIC CHECK (pas_s IS NULL OR pas_s > 0),
    CHECK (debut_utc IS NULL OR fin_utc IS NULL OR debut_utc < fin_utc),
    CHECK (debut_utc IS NOT NULL OR index_sequence IS NOT NULL)
);

CREATE TABLE silver.observation (                        -- une unité observée, toute modalité
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    canal_id        BIGINT NOT NULL REFERENCES ref.canal(id),
    objet_id        BIGINT REFERENCES bronze.objet_media(id),
    fenetre_id      BIGINT REFERENCES silver.fenetre(id),
    cle_source      TEXT NOT NULL,
    qualite         TEXT NOT NULL CHECK (qualite IN ('valide', 'incomplete', 'invalide', 'quarantaine')),
    meta            JSONB NOT NULL DEFAULT '{}'::jsonb,
    UNIQUE (canal_id, cle_source)
);

CREATE TABLE silver.mesure (                             -- capteurs : format long (température, etc.)
    observation_id  BIGINT NOT NULL REFERENCES silver.observation(id),
    ts_utc          TIMESTAMPTZ,
    rang            INTEGER NOT NULL DEFAULT 0,
    valeur          DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (observation_id, rang)
);

CREATE TABLE silver.message_sequence (                   -- message émis par la machine à chaque pas
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    observation_id  BIGINT NOT NULL REFERENCES silver.observation(id),
    ts_utc          TIMESTAMPTZ,
    rang            INTEGER NOT NULL,
    code            TEXT,
    niveau          TEXT CHECK (niveau IN ('info', 'avertissement', 'alarme', 'erreur')),
    texte           TEXT,
    UNIQUE (observation_id, rang)
);

CREATE TABLE silver.etiquette (                          -- vérité de référence, avec son origine
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    observation_id  BIGINT NOT NULL REFERENCES silver.observation(id),
    scenario_id     TEXT REFERENCES ref.scenario(id),
    etat            ref.etat_couleur NOT NULL,
    bloquant        BOOLEAN NOT NULL,
    origine         TEXT NOT NULL CHECK (origine IN ('source', 'expert', 'regle', 'synthetique')),
    pose_par        TEXT REFERENCES ref.utilisateur(id),
    pose_le         TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (etat <> 'rouge' OR bloquant),
    CHECK (NOT (etat = 'vert' AND bloquant))
);

-- ---------------------------------------------------------------- gold : modèles, états, décisions
CREATE TABLE gold.model_version (
    id              TEXT PRIMARY KEY,
    type            TEXT NOT NULL CHECK (type IN ('regle', 'ml', 'diffusion', 'llm', 'embedding')),
    commit_sha      TEXT,
    licence         TEXT,
    config          JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE gold.analyse (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    observation_id  BIGINT NOT NULL REFERENCES silver.observation(id),
    model_id        TEXT NOT NULL REFERENCES gold.model_version(id),
    score           DOUBLE PRECISION NOT NULL,
    seuil           DOUBLE PRECISION,
    confiance       DOUBLE PRECISION CHECK (confiance IS NULL OR confiance BETWEEN 0 AND 1),
    horizon_prediction_h NUMERIC,                        -- panne prédite dans N heures, si prédictif
    cree_le         TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (observation_id, model_id)
);

CREATE TABLE gold.etat_equipement (                      -- historique de couleur, append-only
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    equipement_id   TEXT NOT NULL REFERENCES ref.equipement(id),
    etat            ref.etat_couleur NOT NULL,
    bloquant        BOOLEAN NOT NULL,
    analyse_id      BIGINT REFERENCES gold.analyse(id),
    motif           TEXT NOT NULL,
    depuis_utc      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (etat <> 'rouge' OR bloquant),
    CHECK (etat = 'gris' OR analyse_id IS NOT NULL)      -- gris = absence de donnée, pas d'analyse
);
CREATE INDEX idx_etat_equipement ON gold.etat_equipement (equipement_id, depuis_utc DESC);

CREATE TABLE gold.alerte (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    etat_id         BIGINT NOT NULL UNIQUE REFERENCES gold.etat_equipement(id),
    statut          TEXT NOT NULL DEFAULT 'ouverte' CHECK (statut IN ('ouverte', 'validee', 'rejetee', 'close')),
    cree_le         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE gold.decision (                             -- décision humaine, append-only
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    alerte_id       BIGINT NOT NULL REFERENCES gold.alerte(id),
    decide_par      TEXT NOT NULL REFERENCES ref.utilisateur(id),
    choix           TEXT NOT NULL CHECK (choix IN ('valider', 'rejeter', 'surveiller', 'escalader')),
    motif           TEXT NOT NULL,
    decide_le       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE gold.recommandation (                       -- ex. « poussière : nettoyer le capteur »
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    alerte_id       BIGINT NOT NULL REFERENCES gold.alerte(id),
    model_id        TEXT REFERENCES gold.model_version(id),
    action          TEXT NOT NULL CHECK (action IN ('nettoyer', 'calibrer', 'inspecter', 'remplacer_piece', 'remplacer_equipement', 'surveiller')),
    texte           TEXT NOT NULL,
    statut          TEXT NOT NULL DEFAULT 'proposee' CHECK (statut IN ('proposee', 'acceptee', 'refusee'))
);

CREATE TABLE gold.intervention (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    alerte_id       BIGINT REFERENCES gold.alerte(id),   -- NULL = intervention planifiée / préventive
    equipement_id   TEXT NOT NULL REFERENCES ref.equipement(id),
    responsable_id  TEXT NOT NULL REFERENCES ref.utilisateur(id),
    type            TEXT NOT NULL CHECK (type IN ('preventive', 'corrective', 'remplacement')),
    statut          TEXT NOT NULL CHECK (statut IN ('planifiee', 'en_cours', 'terminee', 'annulee')),
    planifiee_le    TIMESTAMPTZ,
    compte_rendu    TEXT
);

CREATE TABLE gold.cout (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    intervention_id BIGINT REFERENCES gold.intervention(id),
    categorie       TEXT NOT NULL,                       -- piece, main_oeuvre, immobilisation, calcul_ia...
    montant_eur     NUMERIC(12,2),
    statut          ref.statut_chiffre NOT NULL,
    CHECK (statut = 'ND' OR montant_eur IS NOT NULL)
);

-- ---------------------------------------------------------------- rag : assistant technicien (J2)
CREATE TABLE rag.document (
    id              TEXT PRIMARY KEY,
    famille_id      TEXT REFERENCES ref.famille_equipement(id),
    source_id       TEXT NOT NULL REFERENCES ref.source_donnees(id),
    objet_id        BIGINT REFERENCES bronze.objet_media(id),
    titre           TEXT NOT NULL,
    version         TEXT
);

CREATE TABLE rag.segment (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id     TEXT NOT NULL REFERENCES rag.document(id),
    page            INTEGER,
    texte           TEXT NOT NULL,
    sha256          CHAR(64) NOT NULL
    -- embedding vector(384) : à ajouter avec l'extension pgvector si le benchmark le justifie
);

CREATE TABLE rag.question (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    utilisateur_id  TEXT NOT NULL REFERENCES ref.utilisateur(id),
    alerte_id       BIGINT REFERENCES gold.alerte(id),
    texte           TEXT NOT NULL,
    pose_le         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE rag.reponse (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    question_id     BIGINT NOT NULL REFERENCES rag.question(id),
    model_id        TEXT NOT NULL REFERENCES gold.model_version(id),
    texte           TEXT,
    abstention      BOOLEAN NOT NULL DEFAULT FALSE,
    latence_ms      INTEGER,
    tokens_entree   INTEGER,
    tokens_sortie   INTEGER,
    CHECK (abstention OR texte IS NOT NULL)
);

CREATE TABLE rag.citation (
    reponse_id      BIGINT NOT NULL REFERENCES rag.reponse(id),
    segment_id      BIGINT NOT NULL REFERENCES rag.segment(id),
    PRIMARY KEY (reponse_id, segment_id)
);

-- ---------------------------------------------------------------- achats (simulé)
CREATE TABLE achats.fournisseur (
    id              TEXT PRIMARY KEY,
    nom             TEXT NOT NULL
);

CREATE TABLE achats.piece (
    id              TEXT PRIMARY KEY,
    famille_id      TEXT REFERENCES ref.famille_equipement(id),
    libelle         TEXT NOT NULL,
    stock           INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0)
);

CREATE TABLE achats.demande (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    intervention_id BIGINT REFERENCES gold.intervention(id),
    demandeur_id    TEXT NOT NULL REFERENCES ref.utilisateur(id),
    objet           TEXT NOT NULL CHECK (objet IN ('piece', 'equipement')),
    piece_id        TEXT REFERENCES achats.piece(id),
    famille_id      TEXT REFERENCES ref.famille_equipement(id),
    quantite        INTEGER NOT NULL CHECK (quantite > 0),
    statut          TEXT NOT NULL DEFAULT 'soumise' CHECK (statut IN ('soumise', 'approuvee', 'refusee', 'commandee', 'recue')),
    approuve_par    TEXT REFERENCES ref.utilisateur(id),
    CHECK ((objet = 'piece' AND piece_id IS NOT NULL) OR (objet = 'equipement' AND famille_id IS NOT NULL)),
    CHECK (statut IN ('soumise', 'refusee') OR approuve_par IS NOT NULL),
    CHECK (approuve_par IS NULL OR approuve_par <> demandeur_id)   -- pas d'auto-approbation
);

CREATE TABLE achats.commande (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    demande_id      BIGINT NOT NULL UNIQUE REFERENCES achats.demande(id),
    fournisseur_id  TEXT NOT NULL REFERENCES achats.fournisseur(id),
    montant_eur     NUMERIC(12,2),
    statut_montant  ref.statut_chiffre NOT NULL,
    commandee_le    TIMESTAMPTZ NOT NULL DEFAULT now(),
    recue_le        TIMESTAMPTZ
);

-- ---------------------------------------------------------------- audit et traçabilité HITL
-- Règle globale : toute décision opérationnelle est humaine et tracée dans audit.
CREATE TABLE gold.audit (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    acteur          TEXT NOT NULL,                       -- utilisateur ou rôle technique (pas de PII)
    evenement       TEXT NOT NULL,                       -- ex. decision.insert, etat.insert
    cible           TEXT NOT NULL,                       -- table:id
    detail          JSONB NOT NULL DEFAULT '{}'::jsonb,
    horodatage      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE FUNCTION gold.interdire_modification() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '% est append-only : ajouter une nouvelle ligne', TG_TABLE_NAME;
END $$;
CREATE TRIGGER decision_append_only BEFORE UPDATE OR DELETE ON gold.decision
    FOR EACH ROW EXECUTE FUNCTION gold.interdire_modification();
CREATE TRIGGER etat_equipement_append_only BEFORE UPDATE OR DELETE ON gold.etat_equipement
    FOR EACH ROW EXECUTE FUNCTION gold.interdire_modification();
CREATE TRIGGER audit_append_only BEFORE UPDATE OR DELETE ON gold.audit
    FOR EACH ROW EXECUTE FUNCTION gold.interdire_modification();

-- Une décision humaine met à jour le statut de l'alerte et laisse une trace d'audit.
CREATE FUNCTION gold.tracer_decision() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    UPDATE gold.alerte
       SET statut = CASE NEW.choix WHEN 'valider' THEN 'validee'
                                   WHEN 'rejeter' THEN 'rejetee'
                                   ELSE statut END
     WHERE id = NEW.alerte_id;
    INSERT INTO gold.audit (acteur, evenement, cible, detail)
    VALUES (NEW.decide_par, 'decision.insert', 'alerte:' || NEW.alerte_id,
            jsonb_build_object('decision_id', NEW.id, 'choix', NEW.choix));
    RETURN NEW;
END $$;
CREATE TRIGGER decision_tracee AFTER INSERT ON gold.decision
    FOR EACH ROW EXECUTE FUNCTION gold.tracer_decision();

COMMIT;
