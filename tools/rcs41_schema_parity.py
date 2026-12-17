"""Compare the executed SQLite and PostgreSQL V1 relational structures.

Run against a fresh PostgreSQL schema loaded by the CI workflow, using the
standard PGHOST/PGDATABASE/PGUSER/PGPASSWORD environment. No third-party Python
dependency; psql is required. This is not a JMerise export validator.
"""
import json
from pathlib import Path
import sqlite3
import subprocess


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_TABLES = 11
EXPECTED_FKS = 11


def quote_identifier(value):
    return '"' + value.replace('"', '""') + '"'


def sqlite_structure():
    with sqlite3.connect(":memory:") as db:
        db.executescript((ROOT / "sql/001_init_schema.sql").read_text(encoding="utf-8"))
        tables = [
            row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        ]
        result = {}
        for name in tables:
            quoted = quote_identifier(name)
            cols = list(db.execute(f"PRAGMA table_info({quoted})"))
            pk = [c[1] for c in sorted((c for c in cols if c[5]), key=lambda c: c[5])]
            fks = {}
            for row in db.execute(f"PRAGMA foreign_key_list({quoted})"):
                fks.setdefault(row[0], []).append(row)
            fk_rows = []
            for group in fks.values():
                group.sort(key=lambda r: r[1])
                fk_rows.append(([r[3] for r in group], group[0][2], [r[4] for r in group],
                                group[0][5].upper(), group[0][6].upper()))
            unique = []
            for row in db.execute(f"PRAGMA index_list({quoted})"):
                if row[2] and row[3] != "pk":
                    info = list(db.execute(f"PRAGMA index_info({quote_identifier(row[1])})"))
                    unique.append([c[2] for c in sorted(info)])
            result[name] = {
                "columns": sorted(c[1] for c in cols),
                "pk": pk,
                "required_non_pk": sorted(c[1] for c in cols if c[3] and not c[5]),
                "fks": sorted([list(r) for r in fk_rows]),
                "unique": sorted(unique),
                "pk_declared_not_null": sorted(c[1] for c in cols if c[5] and c[3]),
            }
        return result


PG_QUERY = """
SELECT json_build_object(
 'table', t.relname,
 'columns', (SELECT json_agg(a.attname ORDER BY a.attname)
             FROM pg_attribute a WHERE a.attrelid=t.oid AND a.attnum>0 AND NOT a.attisdropped),
 'pk', COALESCE((SELECT json_agg(a.attname ORDER BY k.ord)
                 FROM pg_constraint c
                 CROSS JOIN LATERAL unnest(c.conkey) WITH ORDINALITY AS k(num,ord)
                 JOIN pg_attribute a ON a.attrelid=t.oid AND a.attnum=k.num
                 WHERE c.conrelid=t.oid AND c.contype='p'), '[]'::json),
 'required', COALESCE((SELECT json_agg(a.attname ORDER BY a.attname)
                       FROM pg_attribute a WHERE a.attrelid=t.oid AND a.attnum>0
                       AND NOT a.attisdropped AND a.attnotnull), '[]'::json),
 'fks', COALESCE((SELECT json_agg(json_build_array(
       (SELECT json_agg(a.attname ORDER BY k.ord) FROM unnest(c.conkey) WITH ORDINALITY k(num,ord)
        JOIN pg_attribute a ON a.attrelid=c.conrelid AND a.attnum=k.num),
       parent.relname,
       (SELECT json_agg(a.attname ORDER BY k.ord) FROM unnest(c.confkey) WITH ORDINALITY k(num,ord)
        JOIN pg_attribute a ON a.attrelid=c.confrelid AND a.attnum=k.num),
       CASE c.confupdtype WHEN 'a' THEN 'NO ACTION' WHEN 'r' THEN 'RESTRICT' WHEN 'c' THEN 'CASCADE'
         WHEN 'n' THEN 'SET NULL' WHEN 'd' THEN 'SET DEFAULT' END,
       CASE c.confdeltype WHEN 'a' THEN 'NO ACTION' WHEN 'r' THEN 'RESTRICT' WHEN 'c' THEN 'CASCADE'
         WHEN 'n' THEN 'SET NULL' WHEN 'd' THEN 'SET DEFAULT' END))
       FROM pg_constraint c JOIN pg_class parent ON parent.oid=c.confrelid
       WHERE c.conrelid=t.oid AND c.contype='f'), '[]'::json),
 'unique', COALESCE((SELECT json_agg(
       (SELECT json_agg(a.attname ORDER BY k.ord) FROM unnest(c.conkey) WITH ORDINALITY k(num,ord)
        JOIN pg_attribute a ON a.attrelid=c.conrelid AND a.attnum=k.num))
       FROM pg_constraint c WHERE c.conrelid=t.oid AND c.contype='u'), '[]'::json)
)
FROM pg_class t JOIN pg_namespace n ON n.oid=t.relnamespace
WHERE n.nspname='public' AND t.relkind='r' ORDER BY t.relname;
"""


def postgres_structure():
    output = subprocess.run(
        ["psql", "-X", "-A", "-t", "-v", "ON_ERROR_STOP=1", "-c", PG_QUERY],
        check=True, capture_output=True, text=True,
    ).stdout
    result = {}
    for line in output.splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        result[row["table"]] = {
            "columns": sorted(row["columns"]),
            "pk": row["pk"],
            "required_non_pk": sorted(set(row["required"]) - set(row["pk"])),
            "fks": sorted(row["fks"]),
            "unique": sorted(row["unique"]),
            "pk_declared_not_null": sorted(set(row["required"]) & set(row["pk"])),
        }
    return result


def compare(sqlite, postgres):
    failures = []
    notices = []
    if set(sqlite) != set(postgres):
        failures.append(f"Tables: SQLite={sorted(sqlite)} PostgreSQL={sorted(postgres)}")
    for engine, schema in (("SQLite", sqlite), ("PostgreSQL", postgres)):
        if len(schema) != EXPECTED_TABLES:
            failures.append(f"{engine}: expected {EXPECTED_TABLES} tables, got {len(schema)}")
        count = sum(len(table["fks"]) for table in schema.values())
        if count != EXPECTED_FKS:
            failures.append(f"{engine}: expected {EXPECTED_FKS} FK, got {count}")
    for name in sorted(set(sqlite) & set(postgres)):
        a, b = sqlite[name], postgres[name]
        for field in ("columns", "pk", "required_non_pk", "fks", "unique"):
            if a[field] != b[field]:
                failures.append(f"{name}.{field}: SQLite={a[field]} PostgreSQL={b[field]}")
        if a["pk_declared_not_null"] != b["pk_declared_not_null"]:
            notices.append(f"{name}: PK nullability declaration SQLite={a['pk_declared_not_null']} "
                           f"PostgreSQL={b['pk_declared_not_null']}; see documented SQLite PK semantics")
    return failures, notices


def main():
    sqlite, postgres = sqlite_structure(), postgres_structure()
    failures, notices = compare(sqlite, postgres)
    print(json.dumps({
        "scope": "V1 executed relational structure only",
        "sqlite_tables": len(sqlite), "postgres_tables": len(postgres),
        "sqlite_foreign_keys": sum(len(t["fks"]) for t in sqlite.values()),
        "postgres_foreign_keys": sum(len(t["fks"]) for t in postgres.values()),
        "differences": failures, "pk_nullability_notices": notices,
        "limitations": ["CHECK/type semantics, triggers and runtime privileges not compared",
                        "JMerise MLD not validated", "not a migration test"],
    }, indent=2))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
