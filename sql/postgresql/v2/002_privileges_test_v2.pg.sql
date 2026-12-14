-- Test des privilèges : rôle partagé rcs_app et décideurs nominatifs (revues Elias du 08/12 et du 14/12).
-- Chaque cas doit échouer avec 42501 (insufficient_privilege) ou le code RCS_* attendu.
-- Lancer après 001_schema_v2, 001_smoke_test_v2 et 002_roles_v2. Rôles de test NOLOGIN, sans mot de passe.
\set ON_ERROR_STOP 1
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rcs_test_tech1') THEN
        CREATE ROLE rcs_test_tech1 NOLOGIN IN ROLE rcs_decideur;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rcs_test_resp1') THEN
        CREATE ROLE rcs_test_resp1 NOLOGIN IN ROLE rcs_decideur;
    END IF;
END $$;
UPDATE ref.utilisateur SET role_db = 'rcs_test_tech1' WHERE id = 'tech-1';
UPDATE ref.utilisateur SET role_db = 'rcs_test_resp1' WHERE id = 'resp-1';

CREATE TEMP TABLE cas_priv (n SERIAL, role_session TEXT, requete TEXT, sqlstate_attendu TEXT, code_attendu TEXT);
GRANT ALL ON cas_priv TO PUBLIC;
INSERT INTO cas_priv (role_session, requete, sqlstate_attendu, code_attendu) VALUES
  -- rôle partagé rcs_app : aucune écriture destructive, ni décision ni audit
  ('rcs_app', $q$UPDATE gold.decision SET choix = 'rejeter'$q$, '42501', ''),
  ('rcs_app', $q$DELETE FROM gold.audit$q$, '42501', ''),
  ('rcs_app', $q$TRUNCATE gold.audit$q$, '42501', ''),
  ('rcs_app', $q$DELETE FROM bronze.objet_media$q$, '42501', ''),
  ('rcs_app', $q$UPDATE gold.etat_equipement SET etat = 'vert'$q$, '42501', ''),
  ('rcs_app', $q$ALTER TABLE gold.alerte DISABLE TRIGGER alerte_statut_controle$q$, '42501', ''),
  ('rcs_app', $q$UPDATE gold.intervention SET alerte_id = 2 WHERE id = 1$q$, '42501', ''),
  ('rcs_app', $q$UPDATE gold.alerte SET etat_id = 1 WHERE id = 2$q$, '42501', ''),
  ('rcs_app', $q$SELECT set_config('rcs.decision_id', '1', false); UPDATE gold.alerte SET statut = 'validee' WHERE id = 2$q$, 'P0001', 'RCS_STATUT_ALERTE'),
  ('rcs_app', $q$INSERT INTO gold.audit (acteur, evenement, cible) VALUES ('resp-1', 'decision.insert', 'alerte:2')$q$, '42501', ''),
  ('rcs_app', $q$INSERT INTO gold.decision (alerte_id, decide_par, choix, motif) VALUES (2, 'resp-1', 'valider', 'usurpation')$q$, '42501', ''),
  -- décideur nominatif : il ne peut ni usurper un responsable, ni dépasser son rôle, ni écrire l'audit
  ('rcs_test_tech1', $q$INSERT INTO gold.decision (alerte_id, decide_par, choix, motif) VALUES (2, 'resp-1', 'valider', 'usurpation')$q$, 'P0001', 'RCS_IDENTITE_NON_PROUVEE'),
  ('rcs_test_tech1', $q$INSERT INTO gold.decision (alerte_id, decide_par, choix, motif) VALUES (2, 'tech-1', 'valider', 'hors rôle')$q$, 'P0001', 'RCS_ROLE_NON_HABILITE'),
  ('rcs_test_tech1', $q$INSERT INTO gold.audit (acteur, evenement, cible) VALUES ('tech-1', 'x', 'y')$q$, '42501', ''),
  ('rcs_test_resp1', $q$INSERT INTO gold.decision (alerte_id, decide_par, choix, motif) VALUES (2, 'tech-1', 'escalader', 'au nom d''un autre')$q$, 'P0001', 'RCS_IDENTITE_NON_PROUVEE'),
  ('rcs_test_resp1', $q$UPDATE gold.alerte SET statut = 'validee' WHERE id = 2$q$, '42501', ''),
  ('rcs_test_resp1', $q$INSERT INTO gold.audit (acteur, evenement, cible) VALUES ('resp-1', 'x', 'y')$q$, '42501', '');

DO $$
DECLARE c RECORD; etat TEXT; msg TEXT; ok INT := 0;
BEGIN
  FOR c IN SELECT * FROM cas_priv ORDER BY n LOOP
    etat := NULL;
    BEGIN
      EXECUTE format('SET LOCAL ROLE %I', c.role_session);
      EXECUTE c.requete;
    EXCEPTION WHEN OTHERS THEN
      GET STACKED DIAGNOSTICS etat = RETURNED_SQLSTATE, msg = MESSAGE_TEXT;
    END;
    EXECUTE 'RESET ROLE';
    IF etat IS NULL OR etat <> c.sqlstate_attendu OR position(c.code_attendu IN msg) = 0 THEN
      RAISE EXCEPTION 'PRIVILEGE (cas % sous %) : attendu % %, obtenu % « % »', c.n, c.role_session,
        c.sqlstate_attendu, c.code_attendu, etat, msg;
    END IF;
    ok := ok + 1;
  END LOOP;
  RAISE NOTICE 'OK : % refus de privilège, d''identité ou de garde obtenus', ok;
END $$;

-- Parcours nominal sous les rôles nominatifs : le technicien escalade, le responsable valide,
-- l'application (rcs_app) clôt. L'audit est écrit par les triggers avec la bonne identité.
SET ROLE rcs_test_tech1;
INSERT INTO gold.decision (alerte_id, decide_par, choix, motif) VALUES (2, 'tech-1', 'escalader', 'Dérive confirmée');
RESET ROLE;
SET ROLE rcs_test_resp1;
INSERT INTO gold.decision (alerte_id, decide_par, choix, motif) VALUES (2, 'resp-1', 'valider', 'Vérifié sur place');
RESET ROLE;
SET ROLE rcs_app;
UPDATE gold.alerte SET statut = 'close' WHERE id = 2;
RESET ROLE;
DO $$
BEGIN
  IF (SELECT statut FROM gold.alerte WHERE id = 2) <> 'close' THEN RAISE EXCEPTION 'PARCOURS NOMINATIF BLOQUÉ'; END IF;
  IF (SELECT count(*) FROM gold.audit WHERE cible = 'alerte:2' AND evenement = 'decision.insert'
        AND acteur IN ('tech-1', 'resp-1')) <> 2 THEN RAISE EXCEPTION 'AUDIT DES DÉCISIONS INCORRECT'; END IF;
  IF (SELECT acteur FROM gold.audit WHERE cible = 'alerte:2' AND evenement = 'alerte.close') <> 'rcs_app' THEN
    RAISE EXCEPTION 'ACTEUR DE CLÔTURE INCORRECT';
  END IF;
  RAISE NOTICE 'OK : escalade (tech-1) -> validation (resp-1) -> clôture (rcs_app), audit écrit par les triggers';
END $$;
