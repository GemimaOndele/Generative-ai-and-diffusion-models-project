"""PostgreSQL repositories for the isolated synthetic preview.

The existing, reviewed Python business rules remain authoritative. The adapter
supports only the fixed internal queries used by the two repositories; it is
not an arbitrary SQL translation or query API. Remote connections fail closed.
No database URL or driver diagnostic is sent to clients or printed.
"""
from contextlib import contextmanager, closing
from pathlib import Path
import sqlite3
from urllib.parse import urlsplit

from .demo_persistence import SQLiteDemoWorkflow, SCHEMA_VERSION, FIXTURES
from .inventory_demo import Inventory, ITEMS


class FixedQueries:
    def __init__(self, connection, cursor_factory):
        self.connection = connection
        self.cursor_factory = cursor_factory

    def execute(self, sql, params=()):
        # The outer connection context already holds the transaction lock.
        if sql in {"BEGIN", "BEGIN IMMEDIATE"}:
            return None
        sql = sql.replace("ORDER BY rowid", "ORDER BY ordinal").replace("?", "%s")
        cursor = self.connection.cursor(cursor_factory=self.cursor_factory)
        cursor.execute(sql, params)
        return cursor

    def executemany(self, sql, params):
        cursor = self.connection.cursor(cursor_factory=self.cursor_factory)
        cursor.executemany(sql.replace("?", "%s"), params)
        return cursor

    def commit(self):
        self.connection.commit()


class PostgresStore:
    def __init__(self, dsn, *, allow_loopback=False):
        if not isinstance(dsn, str) or not dsn:
            raise ValueError("private PostgreSQL configuration required")
        try:
            uri = urlsplit(dsn)
            host = uri.hostname or ""
            local = host in {"127.0.0.1", "localhost"}
            if uri.scheme not in {"postgres", "postgresql"} or not uri.username or not uri.password:
                raise ValueError()
            if not (host.endswith(".neon.tech") or (allow_loopback and local)):
                raise ValueError()
        except ValueError:
            raise ValueError("unsupported private database configuration") from None
        self._dsn = dsn
        self._local = local

    @contextmanager
    def connection(self):
        import psycopg2
        from psycopg2.extras import DictCursor

        settings = {"connect_timeout": 10, "application_name": "rcs-synthetic-preview"}
        if self._local:
            settings["sslmode"] = "disable"
        else:
            settings.update(sslmode="verify-full", sslrootcert="/etc/ssl/certs/ca-certificates.crt")
        try:
            with closing(psycopg2.connect(self._dsn, **settings)) as connection:
                with connection:
                    db = FixedQueries(connection, DictCursor)
                    db.execute("SET LOCAL search_path TO rcs_demo, pg_catalog")
                    db.execute("SET LOCAL lock_timeout TO '5s'")
                    db.execute("SET LOCAL statement_timeout TO '8s'")
                    # Small preview: serialize read/write units across instances.
                    # READ COMMITTED gives a fresh snapshot after lock acquisition.
                    db.execute("SELECT pg_advisory_xact_lock(1749202612)")
                    yield db
        except psycopg2.IntegrityError:
            raise sqlite3.IntegrityError("persistent constraint rejected") from None
        except psycopg2.Error:
            raise sqlite3.OperationalError("persistent database unavailable") from None


class PostgresDemoWorkflow(SQLiteDemoWorkflow):
    persistence = "cloud_postgresql"

    def __init__(self, store):
        self.store = store
        with self._connection() as db:
            versions = db.execute("SELECT version FROM demo_meta").fetchall()
            ids = {r[0] for r in db.execute("SELECT resource_id FROM demo_resource")}
            fixed = {r[0] for r in FIXTURES}
            if [r[0] for r in versions] != [SCHEMA_VERSION] or not fixed <= ids or any(
                not x.startswith("TICKET-") for x in ids-fixed
            ):
                raise ValueError("unexpected persistent preview schema")

    def _connection(self, create=False):
        if create:
            raise ValueError("runtime schema creation prohibited")
        return self.store.connection()

    def ticket_photo(self, principal, resource_id):
        return bytes(super().ticket_photo(principal, resource_id))

    def _assignments_available(self, db):
        # Fail soft until sql/rcs_demo_postgres_v9_assignment.sql is applied:
        # assignment is then reported unavailable instead of breaking dossiers.
        return db.execute("SELECT to_regclass('rcs_demo.demo_assignment') IS NOT NULL").fetchone()[0]

    def _planning_available(self, db):
        # Fail soft until sql/rcs_demo_postgres_v10_planning.sql is applied.
        return db.execute("SELECT to_regclass('rcs_demo.demo_planning_event') IS NOT NULL").fetchone()[0]


class PostgresInventory(Inventory):
    persistence = "cloud_postgresql"

    def __init__(self, store):
        self.store = store
        with self._connection() as db:
            ids = {r[0] for r in db.execute("SELECT sku FROM stock_item")}
            if ids != {item[0] for item in ITEMS}:
                raise ValueError("unexpected persistent catalog")

    def _connection(self):
        return self.store.connection()

    def ready(self):
        with self._connection() as db:
            return db.execute("SELECT COUNT(*) FROM stock_item").fetchone()[0] == len(ITEMS)
