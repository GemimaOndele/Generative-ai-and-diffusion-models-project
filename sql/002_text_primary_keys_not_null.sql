-- RCS-42 — migration additive : rendre non nulles les PK textuelles historiques.
-- SQLite accepte NULL dans certaines déclarations TEXT PRIMARY KEY de tables rowid.
-- Échoue explicitement si une ancienne base contient déjà des identifiants NULL :
-- ces lignes doivent être corrigées manuellement avant la migration.
CREATE TEMP TABLE rcs42_pk_null_guard (n INTEGER CHECK (n = 0));
INSERT INTO rcs42_pk_null_guard
SELECT
    (SELECT COUNT(*) FROM source_donnees WHERE id IS NULL) +
    (SELECT COUNT(*) FROM equipement WHERE id IS NULL) +
    (SELECT COUNT(*) FROM utilisateur WHERE id IS NULL);
DROP TABLE rcs42_pk_null_guard;

-- Des triggers garantissent le comportement NOT NULL sans réécrire la migration 001.
CREATE TRIGGER IF NOT EXISTS source_donnees_id_not_null_insert
BEFORE INSERT ON source_donnees
WHEN NEW.id IS NULL
BEGIN SELECT RAISE(ABORT, 'source_donnees.id must not be NULL'); END;

CREATE TRIGGER IF NOT EXISTS source_donnees_id_not_null_update
BEFORE UPDATE OF id ON source_donnees
WHEN NEW.id IS NULL
BEGIN SELECT RAISE(ABORT, 'source_donnees.id must not be NULL'); END;

CREATE TRIGGER IF NOT EXISTS equipement_id_not_null_insert
BEFORE INSERT ON equipement
WHEN NEW.id IS NULL
BEGIN SELECT RAISE(ABORT, 'equipement.id must not be NULL'); END;

CREATE TRIGGER IF NOT EXISTS equipement_id_not_null_update
BEFORE UPDATE OF id ON equipement
WHEN NEW.id IS NULL
BEGIN SELECT RAISE(ABORT, 'equipement.id must not be NULL'); END;

CREATE TRIGGER IF NOT EXISTS utilisateur_id_not_null_insert
BEFORE INSERT ON utilisateur
WHEN NEW.id IS NULL
BEGIN SELECT RAISE(ABORT, 'utilisateur.id must not be NULL'); END;

CREATE TRIGGER IF NOT EXISTS utilisateur_id_not_null_update
BEFORE UPDATE OF id ON utilisateur
WHEN NEW.id IS NULL
BEGIN SELECT RAISE(ABORT, 'utilisateur.id must not be NULL'); END;
