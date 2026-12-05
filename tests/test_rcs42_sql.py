"""RCS-42 — MLD/SQL : migrations versionnées, clés étrangères, contraintes CHECK/UNIQUE."""
import sqlite3
import sys
from pathlib import Path

import unittest
try:
    import pytest
except ModuleNotFoundError as exc:
    if exc.name != "pytest":
        raise
    raise unittest.SkipTest("Suite SQL exécutée par le workflow RCS-42 avec pytest") from exc

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rcs.db import connect  # noqa: E402


@pytest.fixture
def conn():
    c = connect(":memory:")
    try:
        yield c
    finally:
        c.close()


def test_migrations_versioned_and_applied_once(tmp_path):
    db = tmp_path / "m.sqlite"
    connect(db).close()
    c = connect(db)
    assert [r[0] for r in c.execute("SELECT version FROM schema_migrations")] == ["001_init_schema.sql", "002_text_primary_keys_not_null.sql"]
    tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    c.close()
    assert {"source_donnees", "lot_import", "equipement", "observation", "analyse_modele", "alerte",
            "intervention", "utilisateur", "audit", "experiment_run", "experiment_metric"} <= tables


def test_foreign_keys_enforced(conn):
    # Vérifie d'abord le réglage de connexion : une violation rejetée par un trigger
    # ne doit pas être présentée comme une preuve du contrôle des clés étrangères.
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1

    # lot_import n'a pas de trigger métier : le rejet ci-dessous provient de sa FK source_id.
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO lot_import(source_id,fichier,sha256,nb_lignes,nb_acceptees,nb_rejetees,nb_doublons,importe_le) "
            "VALUES ('SOURCE_INEXISTANTE','f','hash-fk',1,1,0,0,'t')"
        )


def test_check_constraints(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO utilisateur VALUES ('x','X','pirate')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO equipement(id, type, criticite) VALUES ('E','t','extreme')")


def test_unique_lot_hash(conn):
    conn.execute("INSERT INTO source_donnees VALUES ('S','n','u','l','c','d')")
    conn.execute("INSERT INTO lot_import(source_id,fichier,sha256,nb_lignes,nb_acceptees,nb_rejetees,nb_doublons,importe_le)"
                 " VALUES ('S','f','h',1,1,0,0,'t')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO lot_import(source_id,fichier,sha256,nb_lignes,nb_acceptees,nb_rejetees,nb_doublons,importe_le)"
                     " VALUES ('S','g','h',1,1,0,0,'t')")


def _alert_fixture(c):
    c.execute("INSERT INTO source_donnees VALUES ('S','n','u','l','c','d')")
    c.execute("INSERT INTO lot_import(source_id,fichier,sha256,nb_lignes,nb_acceptees,nb_rejetees,nb_doublons,importe_le) VALUES ('S','f','h',1,1,0,0,'t')")
    c.execute("INSERT INTO equipement(id,type) VALUES ('E1','t'),('E2','t')")
    c.execute("INSERT INTO observation(equipement_id,lot_id,cle_source,air_temp_k,process_temp_k,rpm,torque_nm,tool_wear_min,label,label_origine) VALUES ('E1',1,'1',300,310,1000,40,0,0,'synthetic'),('E2',1,'2',300,310,1000,40,0,0,'synthetic')")
    c.execute("INSERT INTO analyse_modele(observation_id,model_version,score,seuil,cree_le) VALUES (1,'v1',2,1,'t')")
    c.execute("INSERT INTO utilisateur VALUES ('U','demo','technicien')")


def test_observation_unique_equipment_source_key(conn):
    _alert_fixture(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO observation(equipement_id,lot_id,cle_source,air_temp_k,process_temp_k,rpm,torque_nm,tool_wear_min,label,label_origine) "
            "VALUES ('E1',1,'1',300,310,1000,40,0,0,'synthetic')"
        )


def test_analysis_unique_observation_model_version(conn):
    _alert_fixture(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO analyse_modele(observation_id,model_version,score,seuil,cree_le) "
            "VALUES (1,'v1',2,1,'t2')"
        )


def test_alert_equipment_consistency(conn):
    _alert_fixture(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO alerte(analyse_id,equipement_id,gravite,cree_le) VALUES (1,'E2','info','t')")
    conn.execute("INSERT INTO alerte(analyse_id,equipement_id,gravite,cree_le) VALUES (1,'E1','info','t')")
    for query in ("UPDATE alerte SET equipement_id='E2'", "UPDATE observation SET equipement_id='E2' WHERE id=1", "UPDATE analyse_modele SET observation_id=2"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(query)


def test_terminal_decision_requires_actor_and_timestamp(conn):
    _alert_fixture(conn)
    conn.execute("INSERT INTO alerte(analyse_id,equipement_id,gravite,cree_le) VALUES (1,'E1','info','t')")
    for query in ("UPDATE alerte SET statut='validee'", "UPDATE alerte SET statut='rejetee',decide_par='U'", "UPDATE alerte SET statut='validee',decide_par='U',decide_le=''"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(query)
    conn.execute("UPDATE alerte SET statut='validee',decide_par='U',decide_le='2026-11-24T09:00:00Z'")


def test_metric_split_required_and_unique(conn):
    conn.execute("INSERT INTO experiment_run(jalon,config,cree_le) VALUES ('J1','{}','t')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO experiment_metric(run_id,nom,split) VALUES (1,'f1',NULL)")
    conn.execute("INSERT INTO experiment_metric(run_id,nom,split) VALUES (1,'f1','test')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO experiment_metric(run_id,nom,split) VALUES (1,'f1','test')")


def test_text_primary_keys_reject_null_on_insert_and_update(conn):
    # La migration 002 corrige le comportement SQLite historique sans réécrire 001.
    applied = {r[0] for r in conn.execute("SELECT version FROM schema_migrations")}
    assert "002_text_primary_keys_not_null.sql" in applied

    null_inserts = (
        "INSERT INTO source_donnees(id,nom,url,licence,categorie,date_verif) VALUES (NULL,'n','u','l','c','d')",
        "INSERT INTO equipement(id,type) VALUES (NULL,'t')",
        "INSERT INTO utilisateur(id,pseudonyme,role) VALUES (NULL,'u','technicien')",
    )
    for query in null_inserts:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(query)

    conn.execute("INSERT INTO source_donnees VALUES ('S','n','u','l','c','d')")
    conn.execute("INSERT INTO equipement(id,type) VALUES ('E','t')")
    conn.execute("INSERT INTO utilisateur VALUES ('U','u','technicien')")
    for query in (
        "UPDATE source_donnees SET id=NULL WHERE id='S'",
        "UPDATE equipement SET id=NULL WHERE id='E'",
        "UPDATE utilisateur SET id=NULL WHERE id='U'",
    ):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(query)

def test_observation_foreign_keys_reject_unknown_equipment_and_lot(conn):
    _alert_fixture(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO observation(equipement_id,lot_id,cle_source,air_temp_k,process_temp_k,rpm,torque_nm,tool_wear_min,label,label_origine) "
            "VALUES ('E_INCONNU',1,'x',300,310,1000,40,0,0,'synthetic')"
        )
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO observation(equipement_id,lot_id,cle_source,air_temp_k,process_temp_k,rpm,torque_nm,tool_wear_min,label,label_origine) "
            "VALUES ('E1',999,'y',300,310,1000,40,0,0,'synthetic')"
        )


def test_analysis_foreign_key_rejects_unknown_observation(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO analyse_modele(observation_id,model_version,score,seuil,cree_le) "
            "VALUES (999,'v1',0.9,0.8,'t')"
        )


def test_alert_foreign_keys_and_analysis_uniqueness(conn):
    _alert_fixture(conn)
    # Désactive temporairement le trigger de cohérence pour isoler la FK analyse_id.
    conn.execute("DROP TRIGGER alert_equipment_insert")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO alerte(analyse_id,equipement_id,gravite,cree_le) VALUES (999,'E1','info','t')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO alerte(analyse_id,equipement_id,gravite,decide_par,cree_le) VALUES (1,'E1','info','U_INCONNU','t')")
    conn.execute("INSERT INTO alerte(analyse_id,equipement_id,gravite,cree_le) VALUES (1,'E1','info','t')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO alerte(analyse_id,equipement_id,gravite,cree_le) VALUES (1,'E1','attention','t2')")


def test_intervention_foreign_keys_reject_unknown_references(conn):
    _alert_fixture(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO intervention(alerte_id,equipement_id,responsable_id,cree_le) VALUES (999,'E1','U','t')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO intervention(equipement_id,responsable_id,cree_le) VALUES ('E_INCONNU','U','t')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO intervention(equipement_id,responsable_id,cree_le) VALUES ('E1','U_INCONNU','t')")


def test_intervention_alert_reference_is_optional(conn):
    _alert_fixture(conn)
    # La colonne alerte_id est nullable dans le modèle SQL V1.
    conn.execute("INSERT INTO intervention(equipement_id,responsable_id,cree_le) VALUES ('E1','U','t')")


def test_experiment_metric_foreign_key_rejects_unknown_run(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO experiment_metric(run_id,nom,split,valeur) VALUES (999,'f1','test',0.9)")

def _legacy_database(path):
    """Create an actual V1 database with only migration 001 recorded."""
    from rcs.db import SQL_DIR
    with sqlite3.connect(path) as old:
        old.executescript((SQL_DIR / "001_init_schema.sql").read_text(encoding="utf-8"))
        old.execute("CREATE TABLE schema_migrations (version TEXT PRIMARY KEY, applied_at TEXT NOT NULL)")
        old.execute("INSERT INTO schema_migrations VALUES ('001_init_schema.sql','2026-12-05')")
        _alert_fixture(old)
        old.execute("INSERT INTO alerte(analyse_id,equipement_id,gravite,cree_le) VALUES (1,'E1','info','t')")
        old.execute("INSERT INTO intervention(alerte_id,equipement_id,responsable_id,cree_le) VALUES (1,'E1','U','t')")
        old.commit()


def test_upgrade_existing_v1_preserves_records_and_relationships(tmp_path):
    db = tmp_path / "legacy.sqlite"
    _legacy_database(db)
    with sqlite3.connect(db) as old:
        tables = ["source_donnees", "lot_import", "equipement", "observation",
                  "analyse_modele", "alerte", "intervention", "utilisateur"]
        before = {table: old.execute(f"SELECT * FROM {table} ORDER BY id").fetchall()
                  for table in tables}
    upgraded = connect(db)
    try:
        assert {r[0] for r in upgraded.execute("SELECT version FROM schema_migrations")} == {
            "001_init_schema.sql", "002_text_primary_keys_not_null.sql"}
        assert upgraded.execute("PRAGMA foreign_key_check").fetchall() == []
        for table in tables:
            assert [tuple(row) for row in upgraded.execute(f"SELECT * FROM {table} ORDER BY id")] == before[table]
        with pytest.raises(sqlite3.IntegrityError, match="must not be NULL"):
            upgraded.execute("INSERT INTO equipement(id,type) VALUES (NULL,'t')")
    finally:
        upgraded.close()
    reopened = connect(db)
    try:
        assert reopened.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0] == 2
    finally:
        reopened.close()


@pytest.mark.parametrize("table,insert", [
    ("source_donnees", "INSERT INTO source_donnees VALUES (NULL,'n','u','l','c','d')"),
    ("equipement", "INSERT INTO equipement(id,type) VALUES (NULL,'t')"),
    ("utilisateur", "INSERT INTO utilisateur VALUES (NULL,'u','technicien')"),
])
def test_upgrade_refuses_existing_null_without_marking_migration(tmp_path, table, insert):
    db = tmp_path / "legacy-invalid.sqlite"
    _legacy_database(db)
    with sqlite3.connect(db) as old:
        old.execute(insert)
    with pytest.raises(sqlite3.IntegrityError):
        connect(db)
    with sqlite3.connect(db) as check:
        assert check.execute(f"SELECT COUNT(*) FROM {table} WHERE id IS NULL").fetchone()[0] == 1
        assert check.execute("SELECT version FROM schema_migrations").fetchall() == [("001_init_schema.sql",)]
        assert check.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='trigger' AND name LIKE '%_id_not_null_%'").fetchone()[0] == 0
    # Repair only the deliberately invalid fixture, then retry the migration.
    with sqlite3.connect(db) as repair:
        repair.execute(f"DELETE FROM {table} WHERE id IS NULL")
    repaired = connect(db)
    try:
        assert repaired.execute("PRAGMA foreign_key_check").fetchall() == []
        assert repaired.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0] == 2
    finally:
        repaired.close()
