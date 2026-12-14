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
    -- Codes identiques aux 9 rôles du MVP (#53, src/rcs/access_policy.py.Role) ; aucun droit étendu ici.
    role            TEXT NOT NULL CHECK (role IN ('clinical_staff', 'operator', 'midwife', 'biomedical_technician',
                                                  'biomedical_manager', 'finance', 'procurement', 'supplier', 'it_admin')),
    -- Rôle PostgreSQL qui porte l'identité de cette personne (revue Elias du 14/12) : une décision n'est
    -- acceptée que si decide_par correspond au rôle de la session (current_user).
    role_db         TEXT UNIQUE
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
    CHECK (NOT (etat = 'vert' AND bloquant)),
    CHECK ((etat = 'gris') = (analyse_id IS NULL))       -- gris = absence de donnée, donc jamais d'analyse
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
    CHECK ((statut = 'ND') = (montant_eur IS NULL))      -- ND si et seulement si montant absent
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
    CHECK ((objet = 'piece' AND piece_id IS NOT NULL AND famille_id IS NULL)          -- pièce OU équipement, exclusif
        OR (objet = 'equipement' AND famille_id IS NOT NULL AND piece_id IS NULL)),
    CHECK (statut IN ('soumise', 'refusee') OR approuve_par IS NOT NULL),
    CHECK (approuve_par IS NULL OR approuve_par <> demandeur_id)   -- pas d'auto-approbation
);

CREATE TABLE achats.commande (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    demande_id      BIGINT NOT NULL UNIQUE REFERENCES achats.demande(id),
    fournisseur_id  TEXT NOT NULL REFERENCES achats.fournisseur(id),
    montant_eur     NUMERIC(12,2),
    statut_montant  ref.statut_chiffre NOT NULL,
    CHECK ((statut_montant = 'ND') = (montant_eur IS NULL)),
    commandee_le    TIMESTAMPTZ NOT NULL DEFAULT now(),
    recue_le        TIMESTAMPTZ
);

-- ---------------------------------------------------------------- audit et traçabilité HITL
-- Règle globale : toute décision opérationnelle est humaine et tracée dans audit.
-- Ces triggers sont des garde-fous de cohérence, PAS une sécurité de production : le propriétaire des tables
-- ou un superutilisateur peut les désactiver. L'application se connecte avec le rôle rcs_app sans propriété
-- (002_roles_v2.pg.sql, docs/62 §6).
CREATE TABLE gold.audit (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    acteur          TEXT NOT NULL,                       -- utilisateur ou rôle technique (pas de PII)
    evenement       TEXT NOT NULL,                       -- ex. decision.insert, alerte.statut
    cible           TEXT NOT NULL,                       -- table:id
    detail          JSONB NOT NULL DEFAULT '{}'::jsonb,
    horodatage      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE FUNCTION gold.interdire_modification() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'RCS_APPEND_ONLY: % est en ajout seul', TG_TABLE_NAME;
END $$;
CREATE TRIGGER decision_append_only BEFORE UPDATE OR DELETE ON gold.decision
    FOR EACH ROW EXECUTE FUNCTION gold.interdire_modification();
CREATE TRIGGER etat_equipement_append_only BEFORE UPDATE OR DELETE ON gold.etat_equipement
    FOR EACH ROW EXECUTE FUNCTION gold.interdire_modification();
CREATE TRIGGER audit_append_only BEFORE UPDATE OR DELETE ON gold.audit
    FOR EACH ROW EXECUTE FUNCTION gold.interdire_modification();
-- TRUNCATE contourne les triggers de ligne : on le refuse aussi.
CREATE TRIGGER decision_no_truncate BEFORE TRUNCATE ON gold.decision
    FOR EACH STATEMENT EXECUTE FUNCTION gold.interdire_modification();
CREATE TRIGGER etat_equipement_no_truncate BEFORE TRUNCATE ON gold.etat_equipement
    FOR EACH STATEMENT EXECUTE FUNCTION gold.interdire_modification();
CREATE TRIGGER audit_no_truncate BEFORE TRUNCATE ON gold.audit
    FOR EACH STATEMENT EXECUTE FUNCTION gold.interdire_modification();
CREATE TRIGGER objet_media_no_truncate BEFORE TRUNCATE ON bronze.objet_media
    FOR EACH STATEMENT EXECUTE FUNCTION bronze.interdire_modification();
CREATE TRIGGER lot_import_no_truncate BEFORE TRUNCATE ON bronze.lot_import
    FOR EACH STATEMENT EXECUTE FUNCTION bronze.interdire_modification();

-- ---------------------------------------------------------------- cohérence inter-équipement
-- Une FK simple ne garantit pas que deux références désignent le même équipement : on le vérifie ici.
CREATE FUNCTION silver.observation_meme_equipement() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.fenetre_id IS NOT NULL AND
       (SELECT equipement_id FROM ref.canal WHERE id = NEW.canal_id)
       IS DISTINCT FROM (SELECT equipement_id FROM silver.fenetre WHERE id = NEW.fenetre_id) THEN
        RAISE EXCEPTION 'RCS_EQUIPEMENT_INCOHERENT: canal et fenêtre de deux équipements';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER observation_meme_equipement BEFORE INSERT OR UPDATE ON silver.observation
    FOR EACH ROW EXECUTE FUNCTION silver.observation_meme_equipement();

CREATE FUNCTION gold.equipement_de_analyse(p_analyse BIGINT) RETURNS TEXT LANGUAGE sql STABLE AS $$
    SELECT c.equipement_id FROM gold.analyse a
      JOIN silver.observation o ON o.id = a.observation_id
      JOIN ref.canal c ON c.id = o.canal_id
     WHERE a.id = p_analyse
$$;

CREATE FUNCTION gold.etat_meme_equipement() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.analyse_id IS NOT NULL AND gold.equipement_de_analyse(NEW.analyse_id) IS DISTINCT FROM NEW.equipement_id THEN
        RAISE EXCEPTION 'RCS_EQUIPEMENT_INCOHERENT: analyse d''un autre équipement';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER etat_meme_equipement BEFORE INSERT ON gold.etat_equipement
    FOR EACH ROW EXECUTE FUNCTION gold.etat_meme_equipement();

-- Une alerte ne naît que d'un état orange ou rouge.
CREATE FUNCTION gold.alerte_sur_anomalie() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF (SELECT etat FROM gold.etat_equipement WHERE id = NEW.etat_id) NOT IN ('orange', 'rouge') THEN
        RAISE EXCEPTION 'RCS_ALERTE_SANS_ANOMALIE: alerte sur un état vert ou gris';
    END IF;
    IF NEW.statut <> 'ouverte' THEN
        RAISE EXCEPTION 'RCS_STATUT_ALERTE: une alerte est créée ouverte';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER alerte_sur_anomalie BEFORE INSERT ON gold.alerte
    FOR EACH ROW EXECUTE FUNCTION gold.alerte_sur_anomalie();

-- ---------------------------------------------------------------- parcours de décision (HITL)
-- Parcours : alerte ouverte -> (surveiller | escalader, l'alerte reste ouverte)* -> valider | rejeter (terminal)
--            -> intervention possible seulement sur alerte validée (RG8) -> close.
-- Rôles (alignés MVP #53) : biomedical_technician qualifie (surveiller, escalader) ;
-- biomedical_manager valide ou rejette, et peut aussi surveiller ou escalader.
-- Identité : hors propriétaire des tables (migrations, jeux de test), decide_par doit être l'utilisateur
-- lié au rôle PostgreSQL de la session. Un rôle partagé (rcs_app) ne peut pas décider à la place d'autrui.
CREATE FUNCTION gold.est_proprietaire() RETURNS BOOLEAN LANGUAGE sql STABLE AS $$
    SELECT current_user = (SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid = 'gold.decision'::regclass)
        OR (SELECT rolsuper FROM pg_roles WHERE rolname = current_user)
$$;

CREATE FUNCTION gold.controler_decision() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE r TEXT; s TEXT;
BEGIN
    IF NOT gold.est_proprietaire() AND NEW.decide_par IS DISTINCT FROM
           (SELECT id FROM ref.utilisateur WHERE role_db = current_user) THEN
        RAISE EXCEPTION 'RCS_IDENTITE_NON_PROUVEE: decide_par % ne correspond pas au rôle de session %',
            NEW.decide_par, current_user;
    END IF;
    SELECT role INTO r FROM ref.utilisateur WHERE id = NEW.decide_par;
    SELECT statut INTO s FROM gold.alerte WHERE id = NEW.alerte_id;
    IF s <> 'ouverte' THEN
        RAISE EXCEPTION 'RCS_DECISION_TERMINEE: alerte % déjà %', NEW.alerte_id, s;
    END IF;
    IF NEW.choix IN ('valider', 'rejeter') AND r <> 'biomedical_manager' THEN
        RAISE EXCEPTION 'RCS_ROLE_NON_HABILITE: % ne peut pas %', r, NEW.choix;
    END IF;
    IF NEW.choix IN ('surveiller', 'escalader') AND r NOT IN ('biomedical_technician', 'biomedical_manager') THEN
        RAISE EXCEPTION 'RCS_ROLE_NON_HABILITE: % ne peut pas %', r, NEW.choix;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER decision_controlee BEFORE INSERT ON gold.decision
    FOR EACH ROW EXECUTE FUNCTION gold.controler_decision();

-- Une décision terminale met à jour le statut de l'alerte ; toute décision laisse une trace d'audit.
-- SECURITY DEFINER : seuls les triggers écrivent dans gold.audit ; aucun rôle applicatif n'a INSERT dessus.
CREATE FUNCTION gold.tracer_decision() RETURNS trigger LANGUAGE plpgsql
    SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    IF NEW.choix IN ('valider', 'rejeter') THEN
        UPDATE gold.alerte
           SET statut = CASE NEW.choix WHEN 'valider' THEN 'validee' ELSE 'rejetee' END
         WHERE id = NEW.alerte_id;
    END IF;
    INSERT INTO gold.audit (acteur, evenement, cible, detail)
    VALUES (NEW.decide_par, 'decision.insert', 'alerte:' || NEW.alerte_id,
            jsonb_build_object('decision_id', NEW.id, 'choix', NEW.choix));
    RETURN NEW;
END $$;
CREATE TRIGGER decision_tracee AFTER INSERT ON gold.decision
    FOR EACH ROW EXECUTE FUNCTION gold.tracer_decision();

-- Le statut d'une alerte ne change jamais à la main : validee/rejetee viennent d'une décision,
-- close n'est possible qu'après validee ou rejetee.
CREATE FUNCTION gold.controler_statut_alerte() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.etat_id IS DISTINCT FROM OLD.etat_id THEN
        RAISE EXCEPTION 'RCS_STATUT_ALERTE: etat_id non modifiable';
    END IF;
    IF NEW.statut = OLD.statut THEN
        RETURN NEW;
    END IF;
    -- validee/rejetee seulement si une décision correspondante existe (insérée par un rôle habilité).
    IF OLD.statut = 'ouverte' AND NEW.statut IN ('validee', 'rejetee') AND EXISTS (
           SELECT 1 FROM gold.decision d
            WHERE d.alerte_id = NEW.id
              AND d.choix = CASE NEW.statut WHEN 'validee' THEN 'valider' ELSE 'rejeter' END) THEN
        RETURN NEW;
    END IF;
    IF NEW.statut = 'close' AND OLD.statut IN ('validee', 'rejetee') THEN
        -- Le rôle de la session est mémorisé ici (trigger exécuté avec les droits de l'appelant), puis
        -- écrit dans l'audit par alerte_cloture_tracee (SECURITY DEFINER) dans la même instruction.
        PERFORM set_config('rcs.acteur_cloture', current_user, true);
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'RCS_STATUT_ALERTE: % -> % sans décision', OLD.statut, NEW.statut;
END $$;
CREATE TRIGGER alerte_statut_controle BEFORE UPDATE ON gold.alerte
    FOR EACH ROW EXECUTE FUNCTION gold.controler_statut_alerte();

CREATE FUNCTION gold.tracer_cloture() RETURNS trigger LANGUAGE plpgsql
    SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    INSERT INTO gold.audit (acteur, evenement, cible, detail)
    VALUES (coalesce(nullif(current_setting('rcs.acteur_cloture', true), ''), session_user),
            'alerte.close', 'alerte:' || NEW.id, jsonb_build_object('depuis', OLD.statut));
    PERFORM set_config('rcs.acteur_cloture', '', true);
    RETURN NEW;
END $$;
CREATE TRIGGER alerte_cloture_tracee AFTER UPDATE OF statut ON gold.alerte
    FOR EACH ROW WHEN (NEW.statut = 'close' AND OLD.statut IS DISTINCT FROM 'close')
    EXECUTE FUNCTION gold.tracer_cloture();

-- RG8 : une intervention corrective ou de remplacement liée à une alerte exige une alerte validée
-- et le même équipement.
CREATE FUNCTION gold.controler_intervention() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE s TEXT; e TEXT;
BEGIN
    IF TG_OP = 'UPDATE' AND (NEW.alerte_id IS DISTINCT FROM OLD.alerte_id
                             OR NEW.equipement_id IS DISTINCT FROM OLD.equipement_id) THEN
        RAISE EXCEPTION 'RCS_INTERVENTION_FIGEE: alerte et équipement non modifiables après création';
    END IF;
    IF NEW.alerte_id IS NULL THEN
        RETURN NEW;
    END IF;
    SELECT a.statut, ee.equipement_id INTO s, e
      FROM gold.alerte a JOIN gold.etat_equipement ee ON ee.id = a.etat_id
     WHERE a.id = NEW.alerte_id;
    IF e IS DISTINCT FROM NEW.equipement_id THEN
        RAISE EXCEPTION 'RCS_EQUIPEMENT_INCOHERENT: intervention et alerte sur deux équipements';
    END IF;
    IF TG_OP = 'INSERT' AND s IS DISTINCT FROM 'validee' THEN
        RAISE EXCEPTION 'RCS_ALERTE_NON_VALIDEE: alerte % est %', NEW.alerte_id, s;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER intervention_controlee BEFORE INSERT OR UPDATE ON gold.intervention
    FOR EACH ROW EXECUTE FUNCTION gold.controler_intervention();

-- ---------------------------------------------------------------- achats (simulé)
-- Demande : demandeur technicien, responsable ou achats ; approbateur responsable biomédical ou finance.
-- Commande : uniquement sur demande approuvée, par un rôle achats (contrôle applicatif : l'acteur n'est pas en base).
CREATE FUNCTION achats.controler_demande() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF (SELECT role FROM ref.utilisateur WHERE id = NEW.demandeur_id)
       NOT IN ('biomedical_technician', 'biomedical_manager', 'procurement') THEN
        RAISE EXCEPTION 'RCS_ROLE_NON_HABILITE: demandeur';
    END IF;
    IF NEW.approuve_par IS NOT NULL AND (SELECT role FROM ref.utilisateur WHERE id = NEW.approuve_par)
       NOT IN ('biomedical_manager', 'finance') THEN
        RAISE EXCEPTION 'RCS_ROLE_NON_HABILITE: approbateur';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER demande_controlee BEFORE INSERT OR UPDATE ON achats.demande
    FOR EACH ROW EXECUTE FUNCTION achats.controler_demande();

CREATE FUNCTION achats.controler_commande() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF (SELECT statut FROM achats.demande WHERE id = NEW.demande_id) NOT IN ('approuvee', 'commandee', 'recue') THEN
        RAISE EXCEPTION 'RCS_DEMANDE_NON_APPROUVEE: demande %', NEW.demande_id;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER commande_controlee BEFORE INSERT ON achats.commande
    FOR EACH ROW EXECUTE FUNCTION achats.controler_commande();

COMMIT;
