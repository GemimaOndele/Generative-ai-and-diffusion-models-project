"""RCS-42 — contrôles statiques du schéma PostgreSQL v2 (proposition TP08).

Le chargement réel dans PostgreSQL 16 est vérifié par le workflow rcs42-postgres-v2.yml.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "sql/postgresql/v2/001_schema_v2.pg.sql"
SMOKE = ROOT / "sql/postgresql/v2/001_smoke_test_v2.pg.sql"
ROLES = ROOT / "sql/postgresql/v2/002_roles_v2.pg.sql"
PRIVS = ROOT / "sql/postgresql/v2/002_privileges_test_v2.pg.sql"
DOC = ROOT / "docs/62_rcs42_schema_postgresql_v2.md"


def _tables(sql: str) -> list[str]:
    return re.findall(r"CREATE TABLE (\w+\.\w+)", sql)


def test_31_tables_in_6_medallion_schemas():
    tables = _tables(SCHEMA.read_text(encoding="utf-8"))
    assert len(tables) == 31 == len(set(tables))
    assert {t.split(".")[0] for t in tables} == {"ref", "bronze", "silver", "gold", "rag", "achats"}


def test_colours_and_medallion_are_distinct_notions():
    sql = SCHEMA.read_text(encoding="utf-8")
    assert "ENUM ('vert', 'orange', 'rouge', 'gris')" in sql
    assert "CHECK (etat <> 'rouge' OR bloquant)" in sql      # rouge = bloquant
    assert "CHECK ((etat = 'gris') = (analyse_id IS NULL))" in sql
    assert sql.count("CHECK (NOT (etat = 'vert' AND bloquant))") == 3   # étiquette, scénario, état


def test_hitl_audit_and_append_only_guards():
    sql = SCHEMA.read_text(encoding="utf-8")
    for needle in ("CREATE TABLE gold.audit", "decision_append_only", "etat_equipement_append_only",
                   "audit_append_only", "decision_tracee", "decision_controlee", "alerte_statut_controle",
                   "intervention_controlee", "observation_meme_equipement", "etat_meme_equipement",
                   "commande_controlee", "audit_no_truncate", "objet_media_immuable", "lot_import_immuable",
                   "approuve_par <> demandeur_id"):
        assert needle in sql, needle


def test_no_real_secret_or_patient_data():
    for path in (SCHEMA, SMOKE, PRIVS):
        text = path.read_text(encoding="utf-8").lower()
        for bad in ("api_key", "sk-", "ghp_", "password", "patient_id", "nom_patient"):
            assert bad not in text, (path.name, bad)
    assert "fictives" in SMOKE.read_text(encoding="utf-8")


def test_doc_lists_every_table_and_qualifies_status():
    doc = DOC.read_text(encoding="utf-8")
    for table in _tables(SCHEMA.read_text(encoding="utf-8")):
        assert f"`{table}`" in doc, table
    assert "proposition" in doc.lower() and "ND" in doc


def test_roles_match_the_nine_mvp_roles():
    sql = SCHEMA.read_text(encoding="utf-8")
    for role in ("clinical_staff", "operator", "midwife", "biomedical_technician", "biomedical_manager",
                 "finance", "procurement", "supplier", "it_admin"):
        assert f"'{role}'" in sql, role


def test_smoke_refusals_are_checked_by_sqlstate():
    smoke = SMOKE.read_text(encoding="utf-8")
    assert "RETURNED_SQLSTATE" in smoke and "WHEN OTHERS THEN ok := TRUE" not in smoke


def test_rg8_on_update_and_exclusive_purchase_object():
    sql = SCHEMA.read_text(encoding="utf-8")
    smoke = SMOKE.read_text(encoding="utf-8")
    assert "RCS_INTERVENTION_FIGEE" in sql and "rcs.decision_id" not in sql
    assert "famille_id IS NULL" in sql and "piece_id IS NULL" in sql
    assert smoke.count("RCS_INTERVENTION_FIGEE") == 3


def test_app_role_has_no_destructive_privilege():
    roles = ROLES.read_text(encoding="utf-8")
    assert "NOLOGIN" in roles and "PASSWORD" not in roles.upper()
    for line in roles.splitlines():
        if line.startswith("GRANT") and "rcs_app" in line:
            assert not any(w in line for w in ("DELETE", "TRUNCATE", "ALL PRIVILEGES"))
            assert "UPDATE" not in line or "(" in line          # UPDATE seulement par colonne
    assert "42501" in PRIVS.read_text(encoding="utf-8")


def test_decision_identity_and_audit_are_not_writable_by_shared_role():
    sql = SCHEMA.read_text(encoding="utf-8")
    roles = ROLES.read_text(encoding="utf-8")
    privs = PRIVS.read_text(encoding="utf-8")
    assert "RCS_IDENTITE_NON_PROUVEE" in sql and "role_db" in sql
    assert sql.count("SECURITY DEFINER SET search_path") == 2                      # seuls les triggers écrivent l'audit
    assert "REVOKE INSERT ON gold.decision, gold.audit FROM rcs_app;" in roles
    assert "GRANT INSERT ON gold.decision TO rcs_decideur;" in roles
    assert "INSERT ON gold.audit" not in roles.replace("REVOKE INSERT ON gold.decision, gold.audit", "")
    assert privs.count("RCS_IDENTITE_NON_PROUVEE") >= 2                # usurpation testée dans les deux sens
