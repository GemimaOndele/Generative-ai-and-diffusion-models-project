-- Test des privilèges de rcs_app : chaque cas doit échouer avec 42501 (insufficient_privilege) ou le code RCS_* attendu.
-- Lancer après 001_schema_v2, 001_smoke_test_v2 et 002_roles_v2.
\set ON_ERROR_STOP 1
SET ROLE rcs_app;
DO $$
DECLARE
  cas TEXT[][] := ARRAY[
    ARRAY[$q$UPDATE gold.decision SET choix = 'rejeter'$q$, '42501', ''],
    ARRAY[$q$DELETE FROM gold.audit$q$, '42501', ''],
    ARRAY[$q$TRUNCATE gold.audit$q$, '42501', ''],
    ARRAY[$q$DELETE FROM bronze.objet_media$q$, '42501', ''],
    ARRAY[$q$UPDATE gold.etat_equipement SET etat = 'vert'$q$, '42501', ''],
    ARRAY[$q$ALTER TABLE gold.alerte DISABLE TRIGGER alerte_statut_controle$q$, '42501', ''],
    ARRAY[$q$UPDATE gold.intervention SET alerte_id = 2 WHERE id = 1$q$, '42501', ''],
    ARRAY[$q$SELECT set_config('rcs.decision_id', '1', false); UPDATE gold.alerte SET statut = 'validee' WHERE id = 2$q$, 'P0001', 'RCS_STATUT_ALERTE'],
    ARRAY[$q$UPDATE gold.alerte SET etat_id = 1 WHERE id = 2$q$, '42501', '']
  ];
  i INT; etat TEXT; msg TEXT;
BEGIN
  FOR i IN 1 .. array_length(cas, 1) LOOP
    etat := NULL;
    BEGIN
      EXECUTE cas[i][1];
    EXCEPTION WHEN OTHERS THEN
      GET STACKED DIAGNOSTICS etat = RETURNED_SQLSTATE, msg = MESSAGE_TEXT;
    END;
    IF etat IS NULL OR etat <> cas[i][2] OR position(cas[i][3] IN msg) = 0 THEN
      RAISE EXCEPTION 'PRIVILEGE (cas %) : attendu % %, obtenu % « % »', i, cas[i][2], cas[i][3], etat, msg;
    END IF;
  END LOOP;
  -- Le parcours applicatif reste possible avec ce rôle.
  INSERT INTO gold.decision (alerte_id, decide_par, choix, motif) VALUES (2, 'resp-1', 'valider', 'Vérifié (rôle applicatif)');
  IF (SELECT statut FROM gold.alerte WHERE id = 2) <> 'validee' THEN RAISE EXCEPTION 'PARCOURS APPLICATIF BLOQUÉ'; END IF;
  RAISE NOTICE 'OK : % refus de privilège ou de garde obtenus pour rcs_app, parcours de décision fonctionnel', array_length(cas, 1);
END $$;
RESET ROLE;
