"""UX-04: named technician assignment, reassignment and closure after review.

Synthetic demo only. Checks the server rules (who may assign, who may act once
assigned, closure only by the manager after recorded work, reopen path),
the append-only trail, and the API presentation (display name, opaque handle,
no internal identity).
"""
import io
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from wsgiref.util import setup_testing_defaults
from wsgiref.validate import validator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rcs.access_policy import Principal, Role
from rcs.demo_api import make_app, make_credentials
from rcs.demo_persistence import SQLiteDemoWorkflow
from rcs.demo_workflow import DemoWorkflow, StaleState

TECH_A = "DEMO-biomedical_technician"
TECH_B = "DEMO-NEW-0123456789ab"


def principal(role, identity=None):
    return Principal(identity or "DEMO-" + role.value, "DEMO", frozenset({"RAD"}), role)


class AssignmentRulesMixin:
    def make_workflow(self):
        raise NotImplementedError

    def setUp(self):
        self.w = self.make_workflow()
        self.w.advance(principal(Role.CLINICAL), "DEMO-INCIDENT", "report")

    def view(self, p):
        return next(t for t in self.w.task_view(p) if t["resource_id"] == "DEMO-INCIDENT")

    def test_only_manager_assigns(self):
        for role in Role:
            if role == Role.MANAGER:
                continue
            with self.assertRaises(PermissionError, msg=role):
                self.w.assign(principal(role), "DEMO-INCIDENT", TECH_A)
        event = self.w.assign(principal(Role.MANAGER), "DEMO-INCIDENT", TECH_A, expected_state="reported")
        self.assertEqual((event.action, event.before, event.after), ("assign", "reported", "reported"))

    def test_assignment_reserves_technician_actions(self):
        self.w.assign(principal(Role.MANAGER), "DEMO-INCIDENT", TECH_A)
        self.assertNotIn("qualify", self.view(principal(Role.TECHNICIAN, TECH_B))["actions"])
        with self.assertRaises(PermissionError):
            self.w.advance(principal(Role.TECHNICIAN, TECH_B), "DEMO-INCIDENT", "qualify")
        self.assertEqual(self.view(principal(Role.TECHNICIAN, TECH_A))["assignee_identity"], TECH_A)
        self.w.advance(principal(Role.TECHNICIAN, TECH_A), "DEMO-INCIDENT", "qualify")

    def test_unassigned_keeps_previous_behaviour(self):
        self.w.advance(principal(Role.TECHNICIAN, TECH_B), "DEMO-INCIDENT", "qualify")

    def test_reassignment_is_traced_and_transfers_rights(self):
        self.w.assign(principal(Role.MANAGER), "DEMO-INCIDENT", TECH_A)
        with self.assertRaises(ValueError):
            self.w.assign(principal(Role.MANAGER), "DEMO-INCIDENT", TECH_A)
        event = self.w.assign(principal(Role.MANAGER), "DEMO-INCIDENT", TECH_B)
        self.assertEqual(event.action, "reassign")
        with self.assertRaises(PermissionError):
            self.w.advance(principal(Role.TECHNICIAN, TECH_A), "DEMO-INCIDENT", "qualify")
        self.w.advance(principal(Role.TECHNICIAN, TECH_B), "DEMO-INCIDENT", "qualify")
        history = self.view(principal(Role.MANAGER))["history"]
        self.assertEqual([(h["action"], h.get("assignee_identity")) for h in history],
                         [("report", None), ("assign", TECH_A), ("reassign", TECH_B), ("qualify", None)])

    def test_stale_assignment_refused(self):
        self.w.advance(principal(Role.TECHNICIAN), "DEMO-INCIDENT", "qualify")
        with self.assertRaises(StaleState):
            self.w.assign(principal(Role.MANAGER), "DEMO-INCIDENT", TECH_A, expected_state="reported")

    def test_full_lifecycle_closure_after_manager_review(self):
        m, t = principal(Role.MANAGER), principal(Role.TECHNICIAN, TECH_A)
        self.w.assign(m, "DEMO-INCIDENT", TECH_A)
        self.w.advance(t, "DEMO-INCIDENT", "qualify")
        self.w.advance(m, "DEMO-INCIDENT", "validate")
        self.w.assign(m, "DEMO-INCIDENT", TECH_B)  # intervention reassigned
        with self.assertRaises(PermissionError):
            self.w.advance(t, "DEMO-INCIDENT", "record")
        self.w.advance(principal(Role.TECHNICIAN, TECH_B), "DEMO-INCIDENT", "record")
        # Technician cannot close their own work; manager can reopen or close.
        with self.assertRaises(PermissionError):
            self.w.advance(principal(Role.TECHNICIAN, TECH_B), "DEMO-INCIDENT", "close")
        self.assertEqual(self.w.advance(m, "DEMO-INCIDENT", "reopen").after, "technically_validated")
        self.w.advance(principal(Role.TECHNICIAN, TECH_B), "DEMO-INCIDENT", "record")
        self.assertEqual(self.w.advance(m, "DEMO-INCIDENT", "close").after, "closed")
        closed = self.view(m)
        self.assertEqual(closed["state"], "closed")
        self.assertNotIn("assign", closed["actions"])
        with self.assertRaises(PermissionError):
            self.w.assign(m, "DEMO-INCIDENT", TECH_A)


class MemoryAssignmentTests(AssignmentRulesMixin, unittest.TestCase):
    def make_workflow(self):
        return DemoWorkflow()


class SQLiteAssignmentTests(AssignmentRulesMixin, unittest.TestCase):
    def make_workflow(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        return SQLiteDemoWorkflow(self.tmp.name)

    def test_assignment_trail_is_append_only_and_survives_reopen(self):
        self.w.assign(principal(Role.MANAGER), "DEMO-INCIDENT", TECH_A)
        reopened = SQLiteDemoWorkflow(self.tmp.name)
        task = next(t for t in reopened.task_view(principal(Role.MANAGER)) if t["resource_id"] == "DEMO-INCIDENT")
        self.assertEqual(task["assignee_identity"], TECH_A)
        with reopened._connection() as db:
            for statement in ("UPDATE demo_assignment SET assignee='x'", "DELETE FROM demo_assignment"):
                with self.assertRaises(sqlite3.Error):
                    db.execute(statement)

    def test_projection_stays_bounded_with_many_old_assignments(self):
        from rcs.demo_workflow import HISTORY_LIMIT
        manager = principal(Role.MANAGER)
        for i in range(HISTORY_LIMIT + 15):
            self.w.assign(manager, "DEMO-INCIDENT", TECH_A if i % 2 == 0 else TECH_B)
        last = TECH_A if (HISTORY_LIMIT + 14) % 2 == 0 else TECH_B
        task = self.view(manager)
        self.assertEqual(task["assignee_identity"], last)
        history = task["history"]
        self.assertEqual(len(history), HISTORY_LIMIT)
        # Only the displayed events carry an assignee, each with the right technician.
        expected = [TECH_A if i % 2 == 0 else TECH_B for i in range(15, HISTORY_LIMIT + 15)]
        self.assertEqual([h.get("assignee_identity") for h in history], expected)
        self.assertEqual(self.view(principal(Role.TECHNICIAN, last))["assignee_identity"], last)
        with self.w._connection() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM demo_assignment").fetchone()[0], HISTORY_LIMIT + 15)

    def test_out_of_scope_assignments_are_never_read(self):
        from unittest import mock
        import rcs.demo_persistence as persistence
        manager = principal(Role.MANAGER)
        for i in range(40):
            self.w.assign(manager, "DEMO-INCIDENT", TECH_A if i % 2 == 0 else TECH_B)
        supplier = principal(Role.SUPPLIER, "DEMO-SUPPLIER")
        statements, real_connect = [], sqlite3.connect

        def traced(*args, **kwargs):
            connection = real_connect(*args, **kwargs)
            connection.set_trace_callback(statements.append)
            return connection
        with mock.patch.object(persistence.sqlite3, "connect", traced), \
                mock.patch.object(self.w, "_current_assignee", wraps=self.w._current_assignee) as lookup:
            visible = {t["resource_id"] for t in self.w.task_view(supplier)}
        self.assertNotIn("DEMO-INCIDENT", visible)
        self.assertNotIn("DEMO-INCIDENT", [c.args[1] for c in lookup.call_args_list])
        reads = [s for s in statements if "demo_assignment" in s and s.lstrip().upper().startswith("SELECT")]
        # Only per-dossier indexed lookups and the join restricted to displayed events.
        self.assertTrue(all("WHERE resource_id" in s or "JOIN" in s for s in reads), reads)


class AssignmentAPITests(unittest.TestCase):
    def setUp(self):
        self.tokens, identities = make_credentials()
        self.app = validator(make_app(identities, demo_password_login=True))
        self.sessions = {}

    def call(self, path, role=None, body=None, token=None):
        env = {}
        setup_testing_defaults(env)
        env.update(PATH_INFO=path, HTTP_HOST="127.0.0.1:8765", REMOTE_ADDR="127.0.0.1", QUERY_STRING="")
        if role is not None:
            token = self.tokens[role.value]
        if token:
            env["HTTP_AUTHORIZATION"] = "Bearer " + token
        if body is not None:
            raw = json.dumps(body).encode()
            env.update(REQUEST_METHOD="POST", CONTENT_TYPE="application/json", CONTENT_LENGTH=str(len(raw)))
            env["wsgi.input"] = io.BytesIO(raw)
        status = []
        response = self.app(env, lambda code, headers, exc_info=None: status.append(code))
        try:
            payload = b"".join(response)
        finally:
            response.close()
        return int(status[0].split()[0]), json.loads(payload)

    def technicians(self, role=Role.MANAGER):
        return self.call("/api/technicians", role)

    def test_directory_is_manager_only_and_opaque(self):
        code, body = self.technicians()
        self.assertEqual(code, 200)
        self.assertEqual([t["name"] for t in body["technicians"]], ["technicien"])
        self.assertNotIn("DEMO-", json.dumps(body))
        for role in Role:
            if role != Role.MANAGER:
                self.assertEqual(self.technicians(role)[0], 403, role)

    def test_assign_flow_and_presentation(self):
        handle = self.technicians()[1]["technicians"][0]["id"]
        self.assertEqual(self.call("/api/advance", Role.CLINICAL, {"resource_id": "DEMO-INCIDENT", "action": "report"})[0], 200)
        self.assertEqual(self.call("/api/assign", Role.TECHNICIAN, {"resource_id": "DEMO-INCIDENT", "technician": handle})[0], 403)
        self.assertEqual(self.call("/api/assign", Role.MANAGER, {"resource_id": "DEMO-INCIDENT", "technician": "0" * 16}),
                         (400, {"error": "invalid_assignee"}))
        code, body = self.call("/api/assign", Role.MANAGER, {"resource_id": "DEMO-INCIDENT", "technician": handle,
                                                             "expected_state": "reported"})
        self.assertEqual((code, body["assignee"], body["event"]["action"]), (200, "technicien", "assign"))
        self.assertEqual(self.call("/api/assign", Role.MANAGER, {"resource_id": "DEMO-INCIDENT", "technician": handle}),
                         (400, {"error": "already_assigned"}))
        tech_view = next(t for t in self.call("/api/tasks", Role.TECHNICIAN)[1]["tasks"] if t["resource_id"] == "DEMO-INCIDENT")
        self.assertEqual(tech_view["assignee"], {"name": "technicien", "is_me": True})
        self.assertEqual(tech_view["history"][-1]["assignee"], "technicien")
        self.assertNotIn("assignee_identity", json.dumps(tech_view))
        self.assertNotIn("DEMO-biomedical_technician", json.dumps(tech_view))
        dash = self.call("/api/dashboard", Role.TECHNICIAN)[1]
        mine = next(m for m in dash["operational_metrics"] if m["key"] == "assigned_to_me")
        self.assertEqual(mine["value"], 1)
        admin = self.call("/api/dashboard", Role.ADMIN)[1]
        self.assertNotIn("assignee", json.dumps(admin["transversal"]))

    def test_manager_dashboard_counts_unassigned_and_closure(self):
        self.call("/api/advance", Role.CLINICAL, {"resource_id": "DEMO-INCIDENT", "action": "report"})
        metrics = {m["key"]: m["value"] for m in self.call("/api/dashboard", Role.MANAGER)[1]["operational_metrics"]}
        self.assertEqual((metrics["unassigned_open"], metrics["awaiting_closure"]), (1, 0))
        for role, action in [(Role.TECHNICIAN, "qualify"), (Role.MANAGER, "validate"), (Role.TECHNICIAN, "record")]:
            self.assertEqual(self.call("/api/advance", role, {"resource_id": "DEMO-INCIDENT", "action": action})[0], 200)
        metrics = {m["key"]: m["value"] for m in self.call("/api/dashboard", Role.MANAGER)[1]["operational_metrics"]}
        self.assertEqual(metrics["awaiting_closure"], 1)
        self.assertEqual(self.call("/api/advance", Role.TECHNICIAN, {"resource_id": "DEMO-INCIDENT", "action": "close"})[0], 403)
        code, body = self.call("/api/advance", Role.MANAGER, {"resource_id": "DEMO-INCIDENT", "action": "close",
                                                              "expected_state": "recorded"})
        self.assertEqual((code, body["event"]["after"]), (200, "closed"))

    def test_assign_validates_body(self):
        for body in ({}, {"resource_id": "DEMO-INCIDENT"}, {"resource_id": "DEMO-INCIDENT", "technician": 3},
                     {"resource_id": "DEMO-INCIDENT", "technician": "x", "assignee_identity": "DEMO-x"}):
            self.assertEqual(self.call("/api/assign", Role.MANAGER, body)[0], 400, body)


if __name__ == "__main__":
    unittest.main()
