-- RoboCare Sentinel — schéma v2 : rôles et privilèges de l'application (revue Elias du 08/12).
-- Le propriétaire des tables (celui qui charge 001) garde seul ALTER/TRUNCATE/DISABLE TRIGGER.
-- L'application se connecte avec un rôle de connexion membre de rcs_app, sans propriété.
-- Les rôles sont globaux au cluster : création idempotente. Aucun mot de passe ici.
\set ON_ERROR_STOP 1
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rcs_app') THEN
        CREATE ROLE rcs_app NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
    END IF;
    -- Groupe des personnes habilitées à décider : chaque personne a son propre rôle PostgreSQL membre de
    -- rcs_decideur, lié à ref.utilisateur.role_db. Aucun rôle partagé n'en fait partie.
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rcs_decideur') THEN
        CREATE ROLE rcs_decideur NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
    END IF;
END $$;

BEGIN;
REVOKE ALL ON SCHEMA ref, bronze, silver, gold, rag, achats FROM PUBLIC;
GRANT USAGE ON SCHEMA ref, bronze, silver, gold, rag, achats TO rcs_app;
REVOKE ALL ON ALL TABLES IN SCHEMA ref, bronze, silver, gold, rag, achats FROM PUBLIC, rcs_app, rcs_decideur;

-- Lecture partout ; écriture par ajout seul par défaut.
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA ref, bronze, silver, gold, rag, achats TO rcs_app;
-- Ni décision ni audit en écriture directe pour le rôle partagé (revue Elias du 14/12) :
-- l'audit n'est écrit que par les triggers SECURITY DEFINER ; une décision exige l'identité de la personne.
REVOKE INSERT ON gold.decision, gold.audit FROM rcs_app;

-- Décideurs : lecture minimale et INSERT sur gold.decision, sans aucun autre droit d'écriture.
GRANT USAGE ON SCHEMA ref, gold TO rcs_decideur;
GRANT SELECT ON ref.utilisateur, gold.alerte, gold.decision TO rcs_decideur;
GRANT INSERT ON gold.decision TO rcs_decideur;

-- Mises à jour limitées aux colonnes de suivi (les triggers contrôlent les transitions).
GRANT UPDATE (statut) ON gold.alerte TO rcs_app;
GRANT UPDATE (statut) ON gold.recommandation TO rcs_app;
GRANT UPDATE (statut, planifiee_le, compte_rendu) ON gold.intervention TO rcs_app;
GRANT UPDATE (statut, approuve_par) ON achats.demande TO rcs_app;
GRANT UPDATE (recue_le) ON achats.commande TO rcs_app;
GRANT UPDATE (stock) ON achats.piece TO rcs_app;

-- Pas d'UPDATE, DELETE ni TRUNCATE sur bronze, gold.decision, gold.etat_equipement, gold.audit.
COMMIT;
