"""Read-only PostgreSQL preflight for the RoboCare demo migrations (v1 to v10).

Reports, for each sql/rcs_demo_postgres_v*.sql file, whether every object it
creates (tables, added columns, indexes) and every privilege it grants to the
runtime role are present in the target database, plus a row count of each
rcs_demo table. Nothing is written: the session is opened read-only.

Use it before and after a migration, and after a restore, to compare states:

    RCS_PREFLIGHT_DSN=postgresql://... python scripts/rcs_pg_migration_preflight.py \
        --json before.json
    python scripts/rcs_pg_migration_preflight.py --compare before.json after.json

The DSN is read from the environment only (never from the command line, so it
does not end up in shell history or CI logs). Exit status: 0 when the report
was produced; with --expect-applied VERSION, 1 if a migration up to VERSION is
missing; with --compare, 1 if a table lost rows.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

SQL_DIR = Path(__file__).resolve().parents[1] / "sql"
RUNTIME_ROLE = "rcs_runtime"


def version_key(path: Path) -> tuple[int, int]:
    m = re.search(r"_v(\d+)(?:_(\d+))?(?=[_.])", path.name)
    return (int(m.group(1)), int(m.group(2) or 0)) if m else (0, 0)


def migration_files() -> list[Path]:
    return sorted(SQL_DIR.glob("rcs_demo_postgres_v*.sql"), key=version_key)


def expected_objects(sql: str) -> dict[str, list]:
    """Objects a migration file creates, parsed from its DDL statements."""
    sql = re.sub(r"--[^\n]*", "", sql)
    tables, columns, indexes, grants, sequence_grants = [], [], [], [], []
    for stmt in (s.strip() for s in sql.split(";")):
        flat = " ".join(stmt.split())
        m = re.match(r"CREATE TABLE (?:IF NOT EXISTS )?([a-z_]+)\.([a-z_]+)", flat, re.I)
        if m:
            tables.append([m.group(1), m.group(2)])
        m = re.match(r"ALTER TABLE (?:IF EXISTS )?(?:ONLY )?([a-z_]+)\.([a-z_]+) (.*)", flat, re.I)
        if m:
            for col in re.findall(r"ADD COLUMN (?:IF NOT EXISTS )?([a-z_]+)", m.group(3), re.I):
                columns.append([m.group(1), m.group(2), col])
        m = re.match(r"CREATE (?:UNIQUE )?INDEX (?:IF NOT EXISTS )?([a-z_]+) ON ([a-z_]+)\.", flat, re.I)
        if m:
            indexes.append([m.group(2), m.group(1)])
        m = re.match(r"GRANT (.+?) ON SEQUENCE ([a-z_]+)\.([a-z_]+) TO ([a-z_]+)$", flat, re.I)
        if m:
            if m.group(4) == RUNTIME_ROLE:
                for priv in re.findall(r"(USAGE|SELECT|UPDATE)", m.group(1), re.I):
                    sequence_grants.append([m.group(2), m.group(3), priv.upper()])
            continue
        m = re.match(r"GRANT (.+?) ON (?:TABLE )?([a-z_]+)\.([a-z_]+) TO ([a-z_]+)$", flat, re.I)
        if m and m.group(4) == RUNTIME_ROLE:
            for priv in re.findall(r"(SELECT|INSERT|UPDATE|DELETE)", m.group(1), re.I):
                grants.append([m.group(2), m.group(3), priv.upper()])
    return {"tables": tables, "columns": columns, "indexes": indexes, "grants": grants,
            "sequence_grants": sequence_grants}


def inspect(cur) -> dict:
    report = {"migrations": [], "row_counts": {}}
    for path in migration_files():
        exp = expected_objects(path.read_text(encoding="utf-8"))
        missing = []
        for schema, table in exp["tables"]:
            cur.execute("SELECT to_regclass(%s) IS NOT NULL", (f"{schema}.{table}",))
            if not cur.fetchone()[0]:
                missing.append(f"table {schema}.{table}")
        for schema, table, col in exp["columns"]:
            cur.execute("SELECT 1 FROM information_schema.columns WHERE table_schema=%s AND table_name=%s AND column_name=%s",
                        (schema, table, col))
            if cur.fetchone() is None:
                missing.append(f"column {schema}.{table}.{col}")
        for schema, index in exp["indexes"]:
            cur.execute("SELECT 1 FROM pg_indexes WHERE schemaname=%s AND indexname=%s", (schema, index))
            if cur.fetchone() is None:
                missing.append(f"index {schema}.{index}")
        cur.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (RUNTIME_ROLE,))
        role_exists = cur.fetchone() is not None
        for schema, table, priv in exp["grants"]:
            if not role_exists:
                missing.append(f"role {RUNTIME_ROLE}")
                break
            cur.execute("SELECT to_regclass(%s) IS NOT NULL", (f"{schema}.{table}",))
            if not cur.fetchone()[0]:
                continue  # already reported as a missing table
            if priv == "UPDATE":
                cur.execute("SELECT has_table_privilege(%s,%s,'UPDATE') OR has_any_column_privilege(%s,%s,'UPDATE')",
                            (RUNTIME_ROLE, f"{schema}.{table}", RUNTIME_ROLE, f"{schema}.{table}"))
            else:
                cur.execute("SELECT has_table_privilege(%s,%s,%s)", (RUNTIME_ROLE, f"{schema}.{table}", priv))
            if not cur.fetchone()[0]:
                missing.append(f"grant {priv} on {schema}.{table} to {RUNTIME_ROLE}")
        # A BIGSERIAL insert by the runtime role also needs USAGE on its sequence (v10 planning).
        for schema, seq, priv in exp["sequence_grants"] if role_exists else []:
            cur.execute("SELECT to_regclass(%s) IS NOT NULL", (f"{schema}.{seq}",))
            if not cur.fetchone()[0]:
                missing.append(f"sequence {schema}.{seq}")
                continue
            cur.execute("SELECT has_sequence_privilege(%s,%s,%s)", (RUNTIME_ROLE, f"{schema}.{seq}", priv))
            if not cur.fetchone()[0]:
                missing.append(f"grant {priv} on sequence {schema}.{seq} to {RUNTIME_ROLE}")
        report["migrations"].append({"file": path.name, "version": ".".join(map(str, version_key(path))),
                                     "applied": not missing, "missing": missing})
    cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='rcs_demo' AND table_type='BASE TABLE' ORDER BY 1")
    for (table,) in cur.fetchall():
        cur.execute(f'SELECT count(*) FROM rcs_demo."{table}"')
        report["row_counts"][table] = cur.fetchone()[0]
    return report


def compare(before: dict, after: dict) -> list[str]:
    problems = []
    for table, n in before.get("row_counts", {}).items():
        m = after.get("row_counts", {}).get(table)
        if m is None:
            problems.append(f"{table}: missing after ({n} rows before)")
        elif m < n:
            problems.append(f"{table}: {n} -> {m} rows")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", help="write the report to this file")
    ap.add_argument("--expect-applied", help="fail if a migration up to this version (e.g. 10) is missing")
    ap.add_argument("--compare", nargs=2, metavar=("BEFORE", "AFTER"), help="compare two saved reports, no database access")
    args = ap.parse_args()
    if args.compare:
        before, after = (json.loads(Path(p).read_text(encoding="utf-8")) for p in args.compare)
        problems = compare(before, after)
        print(json.dumps({"rows_lost": problems, "result": "FAIL" if problems else "PASS"}, ensure_ascii=False))
        return 1 if problems else 0
    dsn = os.environ.get("RCS_PREFLIGHT_DSN")
    if not dsn:
        print("RCS_PREFLIGHT_DSN is not set", file=sys.stderr)
        return 2
    import psycopg2
    conn = psycopg2.connect(dsn)
    try:
        conn.set_session(readonly=True, autocommit=False)
        with conn.cursor() as cur:
            report = inspect(cur)
        conn.rollback()
    finally:
        conn.close()
    text = json.dumps(report, ensure_ascii=False, indent=1)
    if args.json:
        Path(args.json).write_text(text + "\n", encoding="utf-8")
    for m in report["migrations"]:
        print(f"v{m['version']:<5} {'OK     ' if m['applied'] else 'MISSING'} {m['file']}" + ("" if m["applied"] else "  " + "; ".join(m["missing"][:3])))
    if args.expect_applied:
        limit = tuple(int(x) for x in args.expect_applied.split("."))
        late = [m["file"] for m in report["migrations"]
                if not m["applied"] and tuple(int(x) for x in m["version"].split(".")) <= limit + (0,) * (2 - len(limit))]
        if late:
            print("missing: " + ", ".join(late), file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
