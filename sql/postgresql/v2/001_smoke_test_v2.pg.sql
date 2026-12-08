-- Test de fumée du brouillon v2 : un scénario par couleur + les contraintes qui doivent refuser.
-- Données entièrement fictives. Lancer après 001_schema_v2.pg.sql :
--   psql -v ON_ERROR_STOP=1 -f 001_schema_v2.pg.sql -f 001_smoke_test_v2.pg.sql
\set ON_ERROR_STOP 1
BEGIN;
INSERT INTO ref.famille_equipement VALUES ('INCUBATEUR', 'Incubateur néonatal', TRUE);
INSERT INTO ref.equipement (id, famille_id, modele, site) VALUES ('INC-001', 'INCUBATEUR', 'fictif', 'site-demo');
INSERT INTO ref.canal (equipement_id, modalite, grandeur, unite, frequence_s, plage_min, plage_max)
VALUES ('INC-001', 'capteur', 'temperature', '°C', 60, 34, 38),
       ('INC-001', 'sequence_messages', 'journal', NULL, 1, NULL, NULL),
       ('INC-001', 'image', 'camera_filtre', NULL, NULL, NULL, NULL);
INSERT INTO ref.source_donnees VALUES ('SYN-01', 'Jeu synthétique RoboCare', 'interne', 'interne', 'synthetique', 'capteur', 'démo POC', TRUE, '2026-11-25');
INSERT INTO ref.utilisateur VALUES ('tech-1', 'Technicien A', 'technicien'), ('resp-1', 'Responsable A', 'responsable_biomedical'), ('ach-1', 'Acheteur A', 'acheteur');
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
INSERT INTO silver.mesure VALUES (1, '2026-11-25 10:00Z', 0, 36.8), (1, '2026-11-25 10:01Z', 1, 41.2);
INSERT INTO silver.etiquette (observation_id, scenario_id, etat, bloquant, origine) VALUES (1, 'SC-R3', 'rouge', TRUE, 'synthetique');
INSERT INTO gold.model_version VALUES ('regle-temp-v1', 'regle', NULL, NULL, '{}');
INSERT INTO gold.analyse (observation_id, model_id, score, seuil, confiance) VALUES (1, 'regle-temp-v1', 0.97, 0.8, 0.9);
INSERT INTO gold.etat_equipement (equipement_id, etat, bloquant, analyse_id, motif) VALUES ('INC-001', 'rouge', TRUE, 1, 'Température 41,2 °C > 38');
INSERT INTO gold.etat_equipement (equipement_id, etat, bloquant, motif) VALUES ('INC-001', 'gris', FALSE, 'Aucun message depuis 10 min');
INSERT INTO gold.alerte (etat_id) VALUES (1);
INSERT INTO gold.decision (alerte_id, decide_par, choix, motif) VALUES (1, 'resp-1', 'escalader', 'Confirmé sur place');
INSERT INTO gold.recommandation (alerte_id, model_id, action, texte) VALUES (1, 'regle-temp-v1', 'remplacer_equipement', 'Remplacer l''incubateur');
INSERT INTO gold.intervention (alerte_id, equipement_id, responsable_id, type, statut) VALUES (1, 'INC-001', 'tech-1', 'remplacement', 'en_cours');
INSERT INTO achats.fournisseur VALUES ('F-1', 'Fournisseur fictif');
INSERT INTO achats.demande (intervention_id, demandeur_id, objet, famille_id, quantite, statut, approuve_par)
VALUES (1, 'tech-1', 'equipement', 'INCUBATEUR', 1, 'approuvee', 'resp-1');
INSERT INTO achats.commande (demande_id, fournisseur_id, statut_montant) VALUES (1, 'F-1', 'ND');
COMMIT;

-- Chaque bloc doit ÉCHOUER (sinon le test s'arrête avec 'CONTRAINTE MANQUANTE').
DO $$
DECLARE cas TEXT[] := ARRAY[
  $q$INSERT INTO silver.etiquette (observation_id, etat, bloquant, origine) VALUES (1, 'rouge', FALSE, 'expert')$q$,
  $q$INSERT INTO silver.etiquette (observation_id, etat, bloquant, origine) VALUES (1, 'vert', TRUE, 'expert')$q$,
  $q$INSERT INTO gold.etat_equipement (equipement_id, etat, bloquant, motif) VALUES ('INC-001', 'orange', FALSE, 'sans analyse')$q$,
  $q$UPDATE bronze.objet_media SET taille_octets = 0$q$,
  $q$DELETE FROM bronze.lot_import$q$,
  $q$INSERT INTO bronze.lot_import (source_id, sha256, nb_objets) VALUES ('SYN-01', repeat('a', 64), 1)$q$,
  $q$INSERT INTO achats.demande (demandeur_id, objet, quantite, statut) VALUES ('tech-1', 'piece', 1, 'soumise')$q$,
  $q$INSERT INTO achats.demande (demandeur_id, objet, famille_id, quantite, statut) VALUES ('tech-1', 'equipement', 'INCUBATEUR', 1, 'approuvee')$q$,
  $q$INSERT INTO gold.cout (categorie, statut) VALUES ('piece', 'mesure')$q$,
  $q$INSERT INTO silver.fenetre (equipement_id) VALUES ('INC-001')$q$,
  $q$INSERT INTO achats.demande (demandeur_id, objet, famille_id, quantite, statut, approuve_par) VALUES ('tech-1', 'equipement', 'INCUBATEUR', 1, 'approuvee', 'tech-1')$q$,
  $q$UPDATE gold.decision SET choix = 'rejeter'$q$,
  $q$DELETE FROM gold.etat_equipement$q$,
  $q$DELETE FROM gold.audit$q$
]; q TEXT; ok BOOLEAN;
BEGIN
  FOREACH q IN ARRAY cas LOOP
    ok := FALSE;
    BEGIN EXECUTE q; EXCEPTION WHEN OTHERS THEN ok := TRUE; END;
    IF NOT ok THEN RAISE EXCEPTION 'CONTRAINTE MANQUANTE : %', q; END IF;
  END LOOP;
  RAISE NOTICE 'OK : % refus attendus obtenus', array_length(cas, 1);
END $$;

-- La décision 'escalader' doit avoir laissé une trace d'audit sans changer le statut de l'alerte.
DO $$
BEGIN
  IF (SELECT count(*) FROM gold.audit WHERE evenement = 'decision.insert' AND cible = 'alerte:1') <> 1 THEN
    RAISE EXCEPTION 'AUDIT MANQUANT pour la décision';
  END IF;
  IF (SELECT statut FROM gold.alerte WHERE id = 1) <> 'ouverte' THEN
    RAISE EXCEPTION 'STATUT ALERTE INATTENDU';
  END IF;
  RAISE NOTICE 'OK : décision tracée dans gold.audit';
END $$;

SELECT e.equipement_id, e.etat, e.bloquant, e.motif FROM gold.etat_equipement e ORDER BY e.id;
