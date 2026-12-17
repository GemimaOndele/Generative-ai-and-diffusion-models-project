-- ----------------------------------------------------------
-- Script MYSQL pour mcd 
-- ----------------------------------------------------------


-- ----------------------------
-- Table: SOURCE_DONNEES
-- Source de données qualifiée (licence, catégorie)
-- ----------------------------
CREATE TABLE SOURCE_DONNEES (
  id_source VARCHAR(10) NOT NULL,
  nom VARCHAR(120),
  url VARCHAR(255),
  licence VARCHAR(60),
  categorie VARCHAR(80),
  date_verif DATE,
  CONSTRAINT SOURCE_DONNEES_PK PRIMARY KEY (id_source)
)ENGINE=InnoDB;


-- ----------------------------
-- Table: AUDIT
-- Journal append-only, volontairement non relié (cible textuelle)
-- ----------------------------
CREATE TABLE AUDIT (
  id_audit INT NOT NULL,
  acteur VARCHAR(40),
  evenement VARCHAR(60),
  cible VARCHAR(80),
  horodatage DATETIME,
  CONSTRAINT AUDIT_PK PRIMARY KEY (id_audit)
)ENGINE=InnoDB;


-- ----------------------------
-- Table: EQUIPEMENT
-- Équipement suivi (fictif ou substitut)
-- ----------------------------
CREATE TABLE EQUIPEMENT (
  id_equipement VARCHAR(20) NOT NULL,
  type VARCHAR(40),
  modele VARCHAR(60),
  site VARCHAR(60),
  criticite VARCHAR(10),
  etat VARCHAR(20),
  est_fictif TINYINT(1),
  CONSTRAINT EQUIPEMENT_PK PRIMARY KEY (id_equipement)
)ENGINE=InnoDB;


-- ----------------------------
-- Table: EXPERIMENT_RUN
-- Exécution d''expérience J1/J2
-- ----------------------------
CREATE TABLE EXPERIMENT_RUN (
  id_run INT NOT NULL,
  jalon CHAR(2),
  config TEXT,
  seed INT,
  materiel VARCHAR(80),
  commit_sha VARCHAR(40),
  cree_le DATETIME,
  CONSTRAINT EXPERIMENT_RUN_PK PRIMARY KEY (id_run)
)ENGINE=InnoDB;


-- ----------------------------
-- Table: UTILISATEUR
-- Technicien, responsable ou admin (pseudonymisé)
-- ----------------------------
CREATE TABLE UTILISATEUR (
  id_utilisateur VARCHAR(20) NOT NULL,
  pseudonyme VARCHAR(40),
  role VARCHAR(15),
  CONSTRAINT UTILISATEUR_PK PRIMARY KEY (id_utilisateur)
)ENGINE=InnoDB;


-- ----------------------------
-- Table: LOT_IMPORT
-- Fichier importé ; sha256 unique (idempotence)
-- ----------------------------
CREATE TABLE LOT_IMPORT (
  id_lot INT NOT NULL,
  fichier VARCHAR(255),
  sha256 CHAR(64),
  nb_lignes INT,
  nb_acceptees INT,
  nb_rejetees INT,
  nb_doublons INT,
  importe_le DATETIME,
  id_source VARCHAR(10) NOT NULL,
  CONSTRAINT LOT_IMPORT_PK PRIMARY KEY (id_lot),
  CONSTRAINT LOT_IMPORT_id_source_FK FOREIGN KEY (id_source) REFERENCES SOURCE_DONNEES (id_source)
)ENGINE=InnoDB;


-- ----------------------------
-- Table: EXPERIMENT_METRIC
-- Métrique d''un run ; identifiée par (run, nom, split)

/******************************************************************************************************
*                                                                                                     *
*      -->    Désolé, il faut activer cette version pour voir la suite du script !                    *
*                                                                                                     *
*******************************************************************************************************/