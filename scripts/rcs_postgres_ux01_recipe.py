"""UX-01 integration recipe on a fresh loopback-only CI PostgreSQL instance.

Covers the features added by UX-01 on the real PostgreSQL repository with the
restricted runtime role: dossier history, stale-state refusal (also under
concurrency), quote amount requirement and dashboard freshness. Creates its own
synthetic ticket so it can run after rcs_postgres_recipe.py on the same database.
Never point this at the hosted preview database.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import unittest
from urllib.parse import urlsplit
from wsgiref.util import setup_testing_defaults

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rcs.access_policy import Role, Principal
from rcs.demo_api import make_app, make_credentials
from rcs.demo_workflow import StaleState
from rcs.postgres_demo import PostgresStore, PostgresDemoWorkflow, PostgresInventory


def principal(role, identity=None):
    return Principal(identity or "DEMO-" + role.value, "DEMO", frozenset({"RAD"}), role)


def task(workflow, role, resource_id):
    return next(t for t in workflow.task_view(principal(role)) if t["resource_id"] == resource_id)


class PostgresUX01Recipe(unittest.TestCase):
    def setUp(self):
        dsn = os.environ["RCS_TEST_POSTGRES_URL"]
        if urlsplit(dsn).hostname not in {"127.0.0.1", "localhost"}:
            self.fail("recipe requires isolated local PostgreSQL")
        self.store = PostgresStore(dsn, allow_loopback=True)

    def test_history_stale_state_and_concurrency(self):
        workflow = PostgresDemoWorkflow(self.store)
        ticket = workflow.create_ticket(principal(Role.CLINICAL, "DEMO-PRIVATE-NAME")).resource_id
        self.assertEqual([h["action"] for h in task(workflow, Role.OPERATOR, ticket)["history"]], ["create"])
        workflow.advance(principal(Role.OPERATOR), ticket, "triage", expected_state="awaiting_triage")
        before = workflow.event_count()
        with self.assertRaises(StaleState):
            PostgresDemoWorkflow(self.store).advance(principal(Role.TECHNICIAN), ticket, "qualify",
                                                     expected_state="awaiting_triage")
        self.assertEqual(PostgresDemoWorkflow(self.store).event_count(), before)

        def qualify(_):
            try:
                PostgresDemoWorkflow(self.store).advance(principal(Role.TECHNICIAN), ticket, "qualify",
                                                         expected_state="reported")
                return "ok"
            except StaleState:
                return "stale"
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(qualify, range(2))), ["ok", "stale"])

        history = task(PostgresDemoWorkflow(self.store), Role.OPERATOR, ticket)["history"]
        self.assertEqual([(h["action"], h["before"], h["after"]) for h in history],
                         [("create", "new", "awaiting_triage"), ("triage", "awaiting_triage", "reported"),
                          ("qualify", "reported", "qualified")])
        # Decision of 15/12/2026: the manager only enters at triage, so the first-level
        # queue event before it is not exposed to them.
        manager = task(PostgresDemoWorkflow(self.store), Role.MANAGER, ticket)["history"]
        self.assertEqual([h["action"] for h in manager], ["triage", "qualify"])
        for row in history + manager:
            datetime.fromisoformat(row["timestamp_utc"])
        self.assertNotIn("DEMO-PRIVATE-NAME", json.dumps(history + manager))
        # The runtime role still cannot rewrite the audit trail behind the history.
        with self.assertRaises(sqlite3.Error):
            with self.store.connection() as db:
                db.execute("UPDATE demo_event SET after='recorded'")
        # Out-of-scope role: ordinary denial, no state hint.
        with self.assertRaises(PermissionError) as ctx:
            workflow.advance(principal(Role.FINANCE), ticket, "validate", expected_state="new")
        self.assertNotIsInstance(ctx.exception, StaleState)

    def test_api_quote_amount_and_freshness(self):
        tokens, identities = make_credentials()
        app = make_app(identities, PostgresDemoWorkflow(self.store), inventory=PostgresInventory(self.store))

        def call(path, role, body=None):
            env = {}
            setup_testing_defaults(env)
            env.update(PATH_INFO=path, HTTP_HOST="127.0.0.1:8765", REMOTE_ADDR="127.0.0.1",
                       HTTP_AUTHORIZATION="Bearer " + tokens[role.value])
            if body is not None:
                raw = json.dumps(body).encode()
                env.update(REQUEST_METHOD="POST", CONTENT_TYPE="application/json", CONTENT_LENGTH=str(len(raw)))
                env["wsgi.input"] = io.BytesIO(raw)
            status = []
            payload = b"".join(app(env, lambda code, headers, exc_info=None: status.append(code)))
            return int(status[0].split()[0]), json.loads(payload)

        dash = call("/api/dashboard", Role.MANAGER)[1]
        self.assertIsNotNone(datetime.fromisoformat(dash["generated_at_utc"]).tzinfo)
        replacement = "DEMO-REPLACEMENT"
        for role, action, state in [(Role.MANAGER, "propose", "technical_review"),
                                    (Role.FINANCE, "financial_approve", "technical_approved"),
                                    (Role.PROCUREMENT, "request_quote", "financial_approved")]:
            self.assertEqual(call("/api/advance", role, {"resource_id": replacement, "action": action,
                                                         "expected_state": state})[0], 200)
        events = PostgresDemoWorkflow(self.store).event_count()
        self.assertEqual(call("/api/advance", Role.SUPPLIER, {"resource_id": replacement, "action": "submit"}),
                         (400, {"error": "quote_amount_required"}))
        self.assertEqual(call("/api/advance", Role.SUPPLIER, {"resource_id": replacement, "action": "submit",
                                                              "quote_cents": 0})[0], 400)
        self.assertEqual(PostgresDemoWorkflow(self.store).event_count(), events)
        code, body = call("/api/advance", Role.SUPPLIER, {"resource_id": replacement, "action": "submit",
                                                          "quote_cents": 49950, "expected_state": "requested"})
        self.assertEqual((code, body["event"]["after"]), (200, "submitted"))
        finance_view = next(t for t in call("/api/tasks", Role.FINANCE)[1]["tasks"] if t["resource_id"] == replacement)
        self.assertEqual(finance_view["quote_cents"], 49950)
        self.assertEqual(finance_view["history"][-1]["action"], "submit")
        # Decision of 15/12/2026: the newly authorized supplier only reads the events from
        # the one that brought the dossier into its scope, never earlier internal stages.
        supplier_view = next(t for t in call("/api/tasks", Role.SUPPLIER)[1]["tasks"] if t["resource_id"] == replacement)
        self.assertEqual([h["action"] for h in supplier_view["history"]], ["request_quote", "submit"])
        self.assertEqual(call("/api/advance", Role.SUPPLIER, {"resource_id": replacement, "action": "submit",
                                                              "quote_cents": 1, "expected_state": "requested"}),
                         (409, {"error": "stale_state"}))


if __name__ == "__main__":
    unittest.main()
