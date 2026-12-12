-- Test de fumée du schéma v2 : parcours nominal complet + refus attendus, chacun identifié par son SQLSTATE
-- et, pour les triggers, par son code RCS_*. Une erreur d'un autre type fait échouer le test.
-- Données entièrement fictives. Lancer dans une base vide après 001_schema_v2.pg.sql :
--   psql -v ON_ERROR_STOP=1 -f 001_schema_v2.pg.sql -f 001_smoke_test_v2.pg.sql
\set ON_ERROR_STOP 1
BEGIN;
INSERT INTO ref.famille_equipement VALUES ('INCUBATEUR', 'Incubateur néonatal', TRUE), ('RESPIRATEUR', 'Respirateur', TRUE);
INSERT INTO ref.equipement (id, famille_id, modele, site) VALUES ('INC-001', 'INCUBATEUR', 'fictif', 'site-demo'),
                                                                ('RESP-001', 'RESPIRATEUR', 'fictif', 'site-demo');
INSERT INTO ref.canal (equipement_id, modalite, grandeur, unite, frequence_s, plage_min, plage_max)
VALUES ('INC-001', 'capteur', 'temperature', '°C', 60, 34, 38),            -- canal 1
       ('INC-001', 'sequence_messages', 'journal', NULL, 1, NULL, NULL),   -- canal 2
       ('INC-001', 'image', 'camera_filtre', NULL, NULL, NULL, NULL),      -- canal 3
       ('RESP-001', 'capteur', 'debit', 'L/min', 1, 0, 60);                -- canal 4
INSERT INTO ref.source_donnees VALUES ('SYN-01', 'Jeu synthétique RoboCare', 'interne', 'interne', 'synthetique', 'capteur', 'démo POC', TRUE, '2026-11-25');
INSERT INTO ref.utilisateur VALUES ('tech-1', 'Technicien A', 'biomedical_technician'),
                                   ('resp-1', 'Responsable A', 'biomedical_manager'),
                                   ('ach-1', 'Acheteur A', 'procurement'),
                                   ('fin-1', 'Finance A', 'finance'),
                                   ('cli-1', 'Soignant A', 'clinical_staff');
INSERT INTO ref.scenario VALUES
 ('SC-V1', 'vert',   'capteur',           'INCUBATEUR', 'SYN-01', 'synthetique', FALSE, 'Température nominale', 'Surveillance'),
 ('SC-O2', 'orange', 'image',             'INCUBATEUR', 'SYN-01', 'synthetique', FALSE, 'Poussière sur le filtre', 'Nettoyer'),
 ('SC-R3', 'rouge',  'capteur',           'INCUBATEUR', 'SYN-01', 'synthetique', TRUE,  'Chauffe hors service', 'Escalade, remplacement'),
 ('SC-G1', 'gris',   'sequence_messages', 'INCUBATEUR', 'SYN-01', 'synthetique', FALSE, 'Perte de communication', 'Vérifier la collecte');

INSERT INTO bronze.lot_import (source_id, sha256, nb_objets) VALUES ('SYN-01', repeat('a', 64), 1);
INSERT INTO bronze.objet_media (lot_id, bucket, cle, sha256, type_mime, taille_octets, modalite)
VALUES (1, 'bronze', 'syn01/temp.csv', repeat('b', 64), 'text/csv', 1024, 'capteur');
INSERT INTO silver.fenetre (equipement_id, debut_utc, fin_utc, pas_s) VALUES ('INC-001', '2026-11-25 10:00Z', '2026-11-25 11:00Z', 60);
INSERT INTO silver.observation (canal_id, objet_id, fenetre_id, cle_source, qualite) VALUES (1, 1, 1, 'row-1', 'valide');
INSERT INTO silver.observation (canal_id, cle_source, qualite) VALUES (4, 'resp-row-1', 'valide');   -- observation 2 (RESP-001)
INSERT INTO silver.mesure VALUES (1, '2026-11-25 10:00Z', 0, 36.8), (1, '2026-11-25 10:01Z', 1, 41.2);
INSERT INTO silver.etiquette (observation_id, scenario_id, etat, bloquant, origine) VALUES (1, 'SC-R3', 'rouge', TRUE, 'synthetique');
INSERT INTO gold.model_version VALUES ('regle-temp-v1', 'regle', NULL, NULL, '{}');
INSERT INTO gold.analyse (observation_id, model_id, score, seuil, confiance) VALUES (1, 'regle-temp-v1', 0.97, 0.8, 0.9);  -- analyse 1 (INC-001)
INSERT INTO gold.analyse (observation_id, model_id, score, seuil, confiance) VALUES (2, 'regle-temp-v1', 0.10, 0.8, 0.9);  -- analyse 2 (RESP-001)
INSERT INTO gold.etat_equipement (equipement_id, etat, bloquant, analyse_id, motif) VALUES ('INC-001', 'rouge', TRUE, 1, 'Température 41,2 °C > 38');  -- état 1
INSERT INTO gold.etat_equipement (equipement_id, etat, bloquant, motif) VALUES ('INC-001', 'gris', FALSE, 'Aucun message depuis 10 min');                 -- état 2
INSERT INTO gold.etat_equipement (equipement_id, etat, bloquant, analyse_id, motif) VALUES ('RESP-001', 'vert', FALSE, 2, 'Débit nominal');             -- état 3
INSERT INTO gold.alerte (etat_id) VALUES (1);
-- Parcours HITL : le technicien escalade (l'alerte reste ouverte), le responsable valide, puis intervention.
INSERT INTO gold.decision (alerte_id, decide_par, choix, motif) VALUES (1, 'tech-1', 'escalader', 'Chauffe anormale');
INSERT INTO gold.decision (alerte_id, decide_par, choix, motif) VALUES (1, 'resp-1', 'valider', 'Confirmé sur place');
INSERT INTO gold.recommandation (alerte_id, model_id, action, texte) VALUES (1, 'regle-temp-v1', 'remplacer_equipement', 'Remplacer l''incubateur');
INSERT INTO gold.intervention (alerte_id, equipement_id, responsable_id, type, statut) VALUES (1, 'INC-001', 'tech-1', 'remplacement', 'en_cours');
INSERT INTO gold.cout (intervention_id, categorie, statut) VALUES (1, 'piece', 'ND');
INSERT INTO achats.fournisseur VALUES ('F-1', 'Fournisseur fictif');
INSERT INTO achats.demande (intervention_id, demandeur_id, objet, famille_id, quantite, statut) VALUES (1, 'tech-1', 'equipement', 'INCUBATEUR', 1, 'soumise');  -- demande 1
INSERT INTO achats.demande (intervention_id, demandeur_id, objet, famille_id, quantite, statut, approuve_par)
VALUES (1, 'tech-1', 'equipement', 'INCUBATEUR', 1, 'approuvee', 'resp-1');                                                                   -- demande 2
INSERT INTO achats.commande (demande_id, fournisseur_id, statut_montant) VALUES (2, 'F-1', 'ND');
COMMIT;

-- Contrôles positifs du parcours nominal.
DO $$
BEGIN
  IF (SELECT statut FROM gold.alerte WHERE id = 1) <> 'validee' THEN RAISE EXCEPTION 'STATUT ALERTE INATTENDU'; END IF;
  IF (SELECT count(*) FROM gold.audit WHERE evenement = 'decision.insert' AND cible = 'alerte:1') <> 2 THEN
    RAISE EXCEPTION 'AUDIT MANQUANT pour les décisions';
  END IF;
  RAISE NOTICE 'OK : parcours escalade -> validation -> intervention, 2 décisions tracées dans gold.audit';
END $$;

-- Chaque cas doit échouer avec le SQLSTATE attendu et, s'il est donné, le code RCS_* attendu dans le message.
-- 23514 = check_violation, 23505 = unique_violation, P0001 = RAISE EXCEPTION d'un trigger.
CREATE TEMP TABLE refus (n SERIAL, requete TEXT, sqlstate_attendu TEXT, code_attendu TEXT);
INSERT INTO refus (requete, sqlstate_attendu, code_attendu) VALUES
  -- couleurs
  ($q$INSERT INTO silver.etiquette (observation_id, etat, bloquant, origine) VALUES (1, 'rouge', FALSE, 'expert')$q$, '23514', NULL),
  ($q$INSERT INTO silver.etiquette (observation_id, etat, bloquant, origine) VALUES (1, 'vert', TRUE, 'expert')$q$, '23514', NULL),
  ($q$INSERT INTO gold.etat_equipement (equipement_id, etat, bloquant, analyse_id, motif) VALUES ('RESP-001', 'vert', TRUE, 2, 'x')$q$, '23514', NULL),
  ($q$INSERT INTO gold.etat_equipement (equipement_id, etat, bloquant, motif) VALUES ('INC-001', 'orange', FALSE, 'sans analyse')$q$, '23514', NULL),
  ($q$INSERT INTO gold.etat_equipement (equipement_id, etat, bloquant, analyse_id, motif) VALUES ('INC-001', 'gris', FALSE, 1, 'gris analysé')$q$, '23514', NULL),
  -- bronze immuable et import idempotent
  ($q$UPDATE bronze.objet_media SET taille_octets = 0$q$, 'P0001', 'bronze est immuable'),
  ($q$DELETE FROM bronze.lot_import$q$, 'P0001', 'bronze est immuable'),
  ($q$TRUNCATE bronze.objet_media, bronze.lot_import CASCADE$q$, 'P0001', 'bronze est immuable'),
  ($q$INSERT INTO bronze.lot_import (source_id, sha256, nb_objets) VALUES ('SYN-01', repeat('a', 64), 1)$q$, '23505', NULL),
  ($q$INSERT INTO silver.fenetre (equipement_id) VALUES ('INC-001')$q$, '23514', NULL),
  -- cohérence inter-équipement
  ($q$INSERT INTO silver.observation (canal_id, fenetre_id, cle_source, qualite) VALUES (4, 1, 'x', 'valide')$q$, 'P0001', 'RCS_EQUIPEMENT_INCOHERENT'),
  ($q$INSERT INTO gold.etat_equipement (equipement_id, etat, bloquant, analyse_id, motif) VALUES ('RESP-001', 'rouge', TRUE, 1, 'x')$q$, 'P0001', 'RCS_EQUIPEMENT_INCOHERENT'),
  ($q$INSERT INTO gold.intervention (alerte_id, equipement_id, responsable_id, type, statut) VALUES (1, 'RESP-001', 'tech-1', 'corrective', 'planifiee')$q$, 'P0001', 'RCS_EQUIPEMENT_INCOHERENT'),
  -- alertes et parcours de décision
  ($q$INSERT INTO gold.alerte (etat_id) VALUES (3)$q$, 'P0001', 'RCS_ALERTE_SANS_ANOMALIE'),
  ($q$INSERT INTO gold.decision (alerte_id, decide_par, choix, motif) VALUES (1, 'resp-1', 'rejeter', 'contradiction')$q$, 'P0001', 'RCS_DECISION_TERMINEE'),
  ($q$UPDATE gold.alerte SET statut = 'ouverte' WHERE id = 1$q$, 'P0001', 'RCS_STATUT_ALERTE'),
  ($q$UPDATE gold.decision SET choix = 'rejeter'$q$, 'P0001', 'RCS_APPEND_ONLY'),
  ($q$DELETE FROM gold.etat_equipement$q$, 'P0001', 'RCS_APPEND_ONLY'),
  ($q$DELETE FROM gold.audit$q$, 'P0001', 'RCS_APPEND_ONLY'),
  ($q$TRUNCATE gold.audit$q$, 'P0001', 'RCS_APPEND_ONLY'),
  -- achats
  ($q$INSERT INTO achats.demande (demandeur_id, objet, quantite, statut) VALUES ('tech-1', 'piece', 1, 'soumise')$q$, '23514', NULL),
  ($q$INSERT INTO achats.demande (demandeur_id, objet, famille_id, quantite, statut) VALUES ('tech-1', 'equipement', 'INCUBATEUR', 1, 'approuvee')$q$, '23514', NULL),
  ($q$INSERT INTO achats.demande (demandeur_id, objet, famille_id, quantite, statut, approuve_par) VALUES ('resp-1', 'equipement', 'INCUBATEUR', 1, 'approuvee', 'resp-1')$q$, '23514', NULL),
  ($q$INSERT INTO achats.demande (demandeur_id, objet, famille_id, quantite, statut) VALUES ('cli-1', 'equipement', 'INCUBATEUR', 1, 'soumise')$q$, 'P0001', 'RCS_ROLE_NON_HABILITE'),
  ($q$INSERT INTO achats.demande (demandeur_id, objet, famille_id, quantite, statut, approuve_par) VALUES ('tech-1', 'equipement', 'INCUBATEUR', 1, 'approuvee', 'ach-1')$q$, 'P0001', 'RCS_ROLE_NON_HABILITE'),
  ($q$INSERT INTO achats.commande (demande_id, fournisseur_id, statut_montant) VALUES (1, 'F-1', 'ND')$q$, 'P0001', 'RCS_DEMANDE_NON_APPROUVEE'),
  ($q$INSERT INTO achats.commande (demande_id, fournisseur_id, montant_eur, statut_montant) VALUES (2, 'F-1', 100, 'ND')$q$, '23514', NULL),
  ($q$INSERT INTO gold.cout (categorie, statut) VALUES ('piece', 'mesure')$q$, '23514', NULL),
  ($q$INSERT INTO gold.cout (categorie, montant_eur, statut) VALUES ('piece', 10, 'ND')$q$, '23514', NULL);

-- Les cas suivants nécessitent une nouvelle alerte ouverte : le rôle non habilité et l'intervention sur alerte non validée.
INSERT INTO gold.etat_equipement (equipement_id, etat, bloquant, analyse_id, motif) VALUES ('INC-001', 'orange', FALSE, 1, 'Dérive légère');  -- état 4
INSERT INTO gold.alerte (etat_id) VALUES (4);                                                                                                 -- alerte 2 ouverte
INSERT INTO gold.etat_equipement (equipement_id, etat, bloquant, analyse_id, motif) VALUES ('INC-001', 'orange', FALSE, 1, 'Faux positif');   -- état 5
INSERT INTO gold.alerte (etat_id) VALUES (5);                                                                                                 -- alerte 3
INSERT INTO gold.decision (alerte_id, decide_par, choix, motif) VALUES (3, 'resp-1', 'rejeter', 'Faux positif confirmé');                       -- alerte 3 rejetee
INSERT INTO achats.piece VALUES ('P-1', 'INCUBATEUR', 'Résistance chauffante', 0);
INSERT INTO refus (requete, sqlstate_attendu, code_attendu) VALUES
  ($q$INSERT INTO gold.decision (alerte_id, decide_par, choix, motif) VALUES (2, 'tech-1', 'valider', 'hors rôle')$q$, 'P0001', 'RCS_ROLE_NON_HABILITE'),
  ($q$INSERT INTO gold.decision (alerte_id, decide_par, choix, motif) VALUES (2, 'cli-1', 'escalader', 'hors rôle')$q$, 'P0001', 'RCS_ROLE_NON_HABILITE'),
  ($q$INSERT INTO gold.intervention (alerte_id, equipement_id, responsable_id, type, statut) VALUES (2, 'INC-001', 'tech-1', 'corrective', 'planifiee')$q$, 'P0001', 'RCS_ALERTE_NON_VALIDEE'),
  ($q$UPDATE gold.alerte SET statut = 'validee' WHERE id = 2$q$, 'P0001', 'RCS_STATUT_ALERTE'),
  ($q$UPDATE gold.alerte SET statut = 'rejetee' WHERE id = 2$q$, 'P0001', 'RCS_STATUT_ALERTE'),
  ($q$SELECT set_config('rcs.decision_id', '1', false); UPDATE gold.alerte SET statut = 'validee' WHERE id = 2$q$, 'P0001', 'RCS_STATUT_ALERTE'),
  -- RG8 sur UPDATE (revue Elias) : une intervention valide ne peut pas être rattachée à une alerte ouverte ou rejetée
  ($q$UPDATE gold.intervention SET alerte_id = 2 WHERE id = 1$q$, 'P0001', 'RCS_INTERVENTION_FIGEE'),
  ($q$UPDATE gold.intervention SET alerte_id = 3 WHERE id = 1$q$, 'P0001', 'RCS_INTERVENTION_FIGEE'),
  ($q$UPDATE gold.intervention SET equipement_id = 'RESP-001' WHERE id = 1$q$, 'P0001', 'RCS_INTERVENTION_FIGEE'),
  ($q$INSERT INTO gold.intervention (alerte_id, equipement_id, responsable_id, type, statut) VALUES (3, 'INC-001', 'tech-1', 'corrective', 'planifiee')$q$, 'P0001', 'RCS_ALERTE_NON_VALIDEE'),
  -- demande exclusive pièce OU équipement
  ($q$INSERT INTO achats.demande (demandeur_id, objet, piece_id, famille_id, quantite, statut) VALUES ('tech-1', 'piece', 'P-1', 'INCUBATEUR', 1, 'soumise')$q$, '23514', NULL),
  ($q$INSERT INTO achats.demande (demandeur_id, objet, piece_id, famille_id, quantite, statut) VALUES ('tech-1', 'equipement', 'P-1', 'INCUBATEUR', 1, 'soumise')$q$, '23514', NULL);

DO $$
DECLARE c RECORD; etat TEXT; msg TEXT; ok INT := 0;
BEGIN
  FOR c IN SELECT * FROM refus ORDER BY n LOOP
    etat := NULL;
    BEGIN
      EXECUTE c.requete;
    EXCEPTION WHEN OTHERS THEN
      GET STACKED DIAGNOSTICS etat = RETURNED_SQLSTATE, msg = MESSAGE_TEXT;
    END;
    IF etat IS NULL THEN
      RAISE EXCEPTION 'CONTRAINTE MANQUANTE (cas %) : %', c.n, c.requete;
    END IF;
    IF etat <> c.sqlstate_attendu OR (c.code_attendu IS NOT NULL AND position(c.code_attendu IN msg) = 0) THEN
      RAISE EXCEPTION 'MAUVAIS REFUS (cas %) : attendu % %, obtenu % « % » pour %', c.n, c.sqlstate_attendu, c.code_attendu, etat, msg, c.requete;
    END IF;
    ok := ok + 1;
  END LOOP;
  RAISE NOTICE 'OK : % refus attendus obtenus, chacun avec son SQLSTATE et son code', ok;
END $$;

-- Contrôles positifs : suivi d'intervention, demande de pièce, clôture après validation (tracée).
UPDATE gold.intervention SET statut = 'terminee', compte_rendu = 'Incubateur remplacé (fictif)' WHERE id = 1;
INSERT INTO achats.demande (demandeur_id, objet, piece_id, quantite, statut) VALUES ('tech-1', 'piece', 'P-1', 1, 'soumise');
UPDATE gold.alerte SET statut = 'close' WHERE id = 1;
DO $$
BEGIN
  IF (SELECT count(*) FROM gold.audit WHERE evenement = 'alerte.close') <> 1 THEN RAISE EXCEPTION 'CLOTURE NON TRACEE'; END IF;
  RAISE NOTICE 'OK : clôture après validation tracée';
END $$;

SELECT e.equipement_id, e.etat, e.bloquant, e.motif FROM gold.etat_equipement e ORDER BY e.id;
