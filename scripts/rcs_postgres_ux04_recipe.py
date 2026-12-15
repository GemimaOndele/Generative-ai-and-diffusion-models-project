"""UX-04 integration recipe on a fresh loopback-only CI PostgreSQL instance.

Covers named technician assignment on the real PostgreSQL repository with the
restricted runtime role, after sql/rcs_demo_postgres_v9_assignment.sql:
assignment, reassignment, assignee-only technical actions, closure by the
manager after human validation, append-only assignment trail and concurrent
assignment. Set RCS_EXPECT_ASSIGNMENT_UNAVAILABLE=1 to check instead that a
database without the v9 migration answers 503 assignment_unavailable without
breaking dossiers. Never point this at the hosted preview database.
"""
from concurrent.futures import ThreadPoolExecutor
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
from rcs.demo_workflow import AssignmentUnavailable
from rcs.postgres_demo import PostgresStore, PostgresDemoWorkflow, PostgresInventory

UNAVAILABLE = os.environ.get("RCS_EXPECT_ASSIGNMENT_UNAVAILABLE") == "1"
TECH_A = "DEMO-" + Role.TECHNICIAN.value
TECH_B = "DEMO-TECH-UX04-B"


def principal(role, identity=None):
    return Principal(identity or "DEMO-" + role.value, "DEMO", frozenset({"RAD"}), role)


def task(workflow, who, resource_id):
    return next((t for t in workflow.task_view(who) if t["resource_id"] == resource_id), None)


class PostgresUX04Recipe(unittest.TestCase):
    def setUp(self):
        dsn = os.environ["RCS_TEST_POSTGRES_URL"]
        if urlsplit(dsn).hostname not in {"127.0.0.1", "localhost"}:
            self.fail("recipe requires isolated local PostgreSQL")
        self.store = PostgresStore(dsn, allow_loopback=True)

    def fresh(self):
        return PostgresDemoWorkflow(self.store)

    def reported_ticket(self):
        workflow = self.fresh()
        ticket = workflow.create_ticket(principal(Role.CLINICAL)).resource_id
        workflow.advance(principal(Role.OPERATOR), ticket, "triage", expected_state="awaiting_triage")
        return ticket

    @unittest.skipUnless(UNAVAILABLE, "only without the v9 migration")
    def test_without_migration_fails_soft(self):
        ticket = self.reported_ticket()
        manager_view = task(self.fresh(), principal(Role.MANAGER), ticket)
        self.assertNotIn("assign", manager_view["actions"])
        self.assertIsNone(manager_view["assignee_identity"])
        with self.assertRaises(AssignmentUnavailable):
            self.fresh().assign(principal(Role.MANAGER), ticket, TECH_A)
        # Dossiers keep working: any technician can still qualify.
        self.fresh().advance(principal(Role.TECHNICIAN, TECH_B), ticket, "qualify", expected_state="reported")

    @unittest.skipIf(UNAVAILABLE, "requires the v9 migration")
    def test_assignment_lifecycle_and_closure(self):
        ticket = self.reported_ticket()
        manager, tech_a, tech_b = principal(Role.MANAGER), principal(Role.TECHNICIAN, TECH_A), \
            principal(Role.TECHNICIAN, TECH_B)
        self.assertIn("assign", task(self.fresh(), manager, ticket)["actions"])
        with self.assertRaises(PermissionError):
            self.fresh().assign(tech_a, ticket, TECH_A)
        self.assertEqual(self.fresh().assign(manager, ticket, TECH_A, expected_state="reported").action, "assign")
        with self.assertRaises(ValueError):
            self.fresh().assign(manager, ticket, TECH_A)
        self.assertNotIn("qualify", task(self.fresh(), tech_b, ticket)["actions"])
        with self.assertRaises(PermissionError):
            self.fresh().advance(tech_b, ticket, "qualify", expected_state="reported")
        self.fresh().advance(tech_a, ticket, "qualify", expected_state="reported")
        self.fresh().advance(manager, ticket, "validate", expected_state="qualified")
        # The validated incident becomes the intervention and keeps its assignee.
        intervention = ticket
        view = task(self.fresh(), manager, intervention)
        self.assertEqual((view["kind"], view["state"], view["assignee_identity"]),
                         ("intervention", "technically_validated", TECH_A))
        self.assertEqual(self.fresh().assign(manager, intervention, TECH_B,
                                             expected_state="technically_validated").action, "reassign")
        with self.assertRaises(PermissionError):
            self.fresh().advance(tech_a, intervention, "record")
        self.fresh().advance(tech_b, intervention, "record", expected_state="technically_validated")
        self.assertNotIn("close", task(self.fresh(), tech_b, intervention)["actions"])
        with self.assertRaises(PermissionError):
            self.fresh().advance(tech_b, intervention, "close")
        self.assertEqual(self.fresh().advance(manager, intervention, "close", expected_state="recorded").after,
                         "closed")
        history = task(self.fresh(), manager, intervention)["history"]
        # Decision of 15/12/2026: the manager enters at triage; the first-level "create"
        # event before it stays in the audit log but is not exposed to them.
        self.assertEqual([h["action"] for h in history], ["triage", "assign", "qualify", "validate",
                                                          "reassign", "record", "close"])
        self.assertEqual([h.get("assignee_identity") for h in history if h["action"] in {"assign", "reassign"}],
                         [TECH_A, TECH_B])
        # The restricted runtime role cannot rewrite or erase the assignment trail.
        for statement in ("UPDATE demo_assignment SET assignee='x'", "DELETE FROM demo_assignment"):
            with self.assertRaises(sqlite3.Error):
                with self.store.connection() as db:
                    db.execute(statement)

    @unittest.skipIf(UNAVAILABLE, "requires the v9 migration")
    def test_concurrent_assignment_is_serialized(self):
        ticket = self.reported_ticket()

        def assign(_):
            try:
                self.fresh().assign(principal(Role.MANAGER), ticket, TECH_B, expected_state="reported")
                return "ok"
            except ValueError:
                return "already"
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(assign, range(2))), ["already", "ok"])

    def test_api_directory_and_assign(self):
        tokens, identities = make_credentials()
        app = make_app(identities, self.fresh(), inventory=PostgresInventory(self.store))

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

        ticket = self.reported_ticket()
        self.assertEqual(call("/api/technicians", Role.TECHNICIAN)[0], 403)
        code, directory = call("/api/technicians", Role.MANAGER)
        self.assertEqual(code, 200)
        handle = directory["technicians"][0]["id"]
        self.assertNotIn("DEMO-", json.dumps(directory))
        body = {"resource_id": ticket, "technician": handle, "expected_state": "reported"}
        code, answer = call("/api/assign", Role.MANAGER, body)
        if UNAVAILABLE:
            self.assertEqual((code, answer), (503, {"error": "assignment_unavailable"}))
            return
        self.assertEqual((code, answer["event"]["action"]), (200, "assign"))
        self.assertEqual(call("/api/assign", Role.MANAGER, body), (400, {"error": "already_assigned"}))
        self.assertEqual(call("/api/assign", Role.MANAGER, dict(body, expected_state="qualified")),
                         (409, {"error": "stale_state"}))
        self.assertEqual(call("/api/assign", Role.TECHNICIAN, body), (403, {"error": "operation_denied"}))
        tech_view = next(t for t in call("/api/tasks", Role.TECHNICIAN)[1]["tasks"] if t["resource_id"] == ticket)
        self.assertEqual(tech_view["assignee"], {"name": directory["technicians"][0]["name"],
                                                 "is_me": tech_view["assignee"]["is_me"]})
        self.assertNotIn("assignee_identity", json.dumps(tech_view))


if __name__ == "__main__":
    unittest.main()
