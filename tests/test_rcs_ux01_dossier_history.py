"""UX-01: dossier audit history, stale-state guard and dashboard freshness.

Synthetic demo only. These tests check that the UI receives a server-owned
history of human transitions, that an action sent from an outdated screen is
refused without writing anything, and that the dashboard says when its figures
were computed on the server.
"""
import io
import json
import sys
import tempfile
import unittest
from unittest import mock
from datetime import datetime
from pathlib import Path
from wsgiref.util import setup_testing_defaults
from wsgiref.validate import validator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rcs.access_policy import Principal, Role
from rcs.demo_api import make_app, make_credentials
from rcs.demo_persistence import SQLiteDemoWorkflow
from rcs.demo_workflow import DemoWorkflow, StaleState, HISTORY_LIMIT


def principal(role, identity="DEMO-USER"):
    return Principal(identity, "DEMO", frozenset({"RAD"}), role)


class WorkflowHistoryMixin:
    def make_workflow(self):
        raise NotImplementedError

    def setUp(self):
        self.w = self.make_workflow()

    def incident(self, role):
        return next(t for t in self.w.task_view(principal(role)) if t["resource_id"] == "DEMO-INCIDENT")

    def test_history_starts_empty_and_records_each_human_transition(self):
        self.assertEqual(self.incident(Role.CLINICAL)["history"], [])
        self.w.advance(principal(Role.CLINICAL), "DEMO-INCIDENT", "report")
        self.w.advance(principal(Role.TECHNICIAN), "DEMO-INCIDENT", "qualify")
        history = self.incident(Role.MANAGER)["history"]
        self.assertEqual([(h["action"], h["before"], h["after"], h["role"]) for h in history],
                         [("report", "new", "reported", "clinical_staff"),
                          ("qualify", "reported", "qualified", "biomedical_technician")])
        for row in history:
            self.assertEqual(set(row), {"trace_id", "action", "before", "after", "role", "timestamp_utc"})
            datetime.fromisoformat(row["timestamp_utc"])

    def test_history_never_exposes_identity(self):
        self.w.advance(principal(Role.CLINICAL, "DEMO-PRIVATE-NAME"), "DEMO-INCIDENT", "report")
        self.assertNotIn("DEMO-PRIVATE-NAME", json.dumps(self.incident(Role.TECHNICIAN)))

    def test_history_only_on_dossiers_the_role_can_see(self):
        self.w.advance(principal(Role.MANAGER), "DEMO-REPLACEMENT", "propose")
        for task in self.w.task_view(principal(Role.CLINICAL)):
            self.assertNotEqual(task["resource_id"], "DEMO-REPLACEMENT")

    def test_scope_revocation_on_incident_to_intervention(self):
        def tasks(role):
            return {row["resource_id"]: row for row in self.w.task_view(principal(role))}
        self.w.advance(principal(Role.CLINICAL), "DEMO-INCIDENT", "report")
        self.w.advance(principal(Role.TECHNICIAN), "DEMO-INCIDENT", "qualify")
        for role in (Role.CLINICAL, Role.OPERATOR, Role.MIDWIFE):
            self.assertIn("DEMO-INCIDENT", tasks(role))
        self.w.advance(principal(Role.MANAGER), "DEMO-INCIDENT", "validate")
        for role in (Role.CLINICAL, Role.OPERATOR, Role.MIDWIFE, Role.FINANCE,
                     Role.PROCUREMENT, Role.SUPPLIER, Role.ADMIN):
            self.assertNotIn("DEMO-INCIDENT", tasks(role))
        for role in (Role.TECHNICIAN, Role.MANAGER):
            self.assertEqual(tasks(role)["DEMO-INCIDENT"]["kind"], "intervention")

    def test_supplier_scope_changes_only_for_assigned_supplier(self):
        dossier = "DEMO-REPLACEMENT"
        assigned = principal(Role.SUPPLIER, "DEMO-SUPPLIER")
        other = principal(Role.SUPPLIER, "DEMO-OTHER-SUPPLIER")
        foreign = Principal("DEMO-SUPPLIER", "OTHER", frozenset({"RAD"}), Role.SUPPLIER)
        wrong_service = Principal("DEMO-SUPPLIER", "DEMO", frozenset({"OTHER"}), Role.SUPPLIER)
        inactive = Principal("DEMO-SUPPLIER", "DEMO", frozenset({"RAD"}), Role.SUPPLIER, False)
        def tasks(user):
            return {row["resource_id"]: row for row in self.w.task_view(user)}
        def check_denied(*users):
            for user in users:
                self.assertNotIn(dossier, tasks(user))
        self.w.advance(principal(Role.MANAGER), dossier, "propose")
        self.w.advance(principal(Role.FINANCE), dossier, "financial_approve")
        check_denied(assigned, other, foreign, wrong_service, inactive)
        self.w.advance(principal(Role.PROCUREMENT), dossier, "request_quote")
        self.assertEqual(tasks(assigned)[dossier]["kind"], "quote")
        check_denied(other, foreign, wrong_service, inactive)
        self.w.advance(assigned, dossier, "submit", quote_cents=49950)
        self.w.advance(principal(Role.PROCUREMENT), dossier, "order")
        self.assertEqual(tasks(assigned)[dossier]["kind"], "purchase")
        check_denied(other, foreign, wrong_service, inactive)
        for role in (Role.CLINICAL, Role.OPERATOR, Role.MIDWIFE, Role.TECHNICIAN,
                     Role.MANAGER, Role.ADMIN):
            check_denied(principal(role))
        # Business decision of 15/12/2026 (Aminata, PR #75): the newly authorized
        # supplier starts at the event that brought the dossier into its scope.
        self.assertEqual([h["action"] for h in tasks(assigned)[dossier]["history"]],
                         ["request_quote", "submit", "order"])

    def test_newly_authorized_roles_never_see_earlier_internal_events(self):
        """Decision of 15/12/2026: replacement -> quote -> purchase, no leak of earlier stages."""
        def history(user, dossier="DEMO-INCIDENT"):
            row = next((t for t in self.w.task_view(user) if t["resource_id"] == dossier), None)
            return None if row is None else [h["action"] for h in row["history"]]
        internal = {"report", "qualify", "validate"}
        steps = [(Role.CLINICAL, "report"), (Role.TECHNICIAN, "qualify"), (Role.MANAGER, "validate"),
                 (Role.TECHNICIAN, "recommend_replacement"), (Role.MANAGER, "propose"),
                 (Role.FINANCE, "financial_approve"), (Role.PROCUREMENT, "request_quote")]
        for role, action in steps:
            self.w.advance(principal(role), "DEMO-INCIDENT", action)
        # The full log is kept for traceability.
        self.assertGreaterEqual(self.w.event_count(), len(steps))
        # Procurement enters when the replacement is recommended, finance when it is proposed.
        self.assertEqual(history(principal(Role.PROCUREMENT)),
                         ["recommend_replacement", "propose", "financial_approve", "request_quote"])
        self.assertEqual(history(principal(Role.FINANCE)), ["propose", "financial_approve", "request_quote"])
        # Roles that lost the dossier lose its whole history.
        for role in (Role.CLINICAL, Role.OPERATOR, Role.MIDWIFE, Role.TECHNICIAN, Role.MANAGER, Role.ADMIN):
            self.assertIsNone(history(principal(role)))
        # Supplier path on the assigned replacement dossier, down to the purchase.
        supplier = principal(Role.SUPPLIER, "DEMO-SUPPLIER")
        self.w.advance(principal(Role.MANAGER), "DEMO-REPLACEMENT", "propose")
        self.w.advance(principal(Role.FINANCE), "DEMO-REPLACEMENT", "financial_approve")
        self.assertIsNone(history(supplier, "DEMO-REPLACEMENT"))
        self.w.advance(principal(Role.PROCUREMENT), "DEMO-REPLACEMENT", "request_quote")
        self.assertEqual(history(supplier, "DEMO-REPLACEMENT"), ["request_quote"])
        self.w.advance(supplier, "DEMO-REPLACEMENT", "submit", quote_cents=49950)
        self.w.advance(principal(Role.PROCUREMENT), "DEMO-REPLACEMENT", "order")
        self.assertEqual(history(supplier, "DEMO-REPLACEMENT"), ["request_quote", "submit", "order"])
        # No earlier internal event, trace id or role label of those stages reaches the new readers.
        hidden = {h["trace_id"] for h in self.w_full_history("DEMO-INCIDENT") if h["action"] in internal | {"recommend_replacement"}}
        for user, dossier in ((principal(Role.FINANCE), "DEMO-INCIDENT"),
                              (principal(Role.PROCUREMENT), "DEMO-INCIDENT"),
                              (supplier, "DEMO-REPLACEMENT")):
            rows = next(t for t in self.w.task_view(user) if t["resource_id"] == dossier)["history"]
            self.assertFalse(internal & {h["action"] for h in rows})
            self.assertNotIn("clinical_staff", {h["role"] for h in rows})
        finance_rows = json.dumps(next(t for t in self.w.task_view(principal(Role.FINANCE))
                                       if t["resource_id"] == "DEMO-INCIDENT"))
        for trace in hidden:
            self.assertNotIn(trace, finance_rows)

    def w_full_history(self, dossier):
        """Events of one dossier straight from the stored log, for the test only."""
        events = getattr(self.w, "_events", None)
        if events is not None:
            return [{"trace_id": e.trace_id, "action": e.action} for e in events if e.resource_id == dossier]
        with self.w._connection() as db:
            return [{"trace_id": t, "action": a} for t, a in
                    db.execute("SELECT trace_id, action FROM demo_event WHERE resource_id=?", (dossier,))]

    def test_expected_state_matching_is_accepted(self):
        event = self.w.advance(principal(Role.CLINICAL), "DEMO-INCIDENT", "report", expected_state="new")
        self.assertEqual(event.after, "reported")

    def test_stale_expected_state_is_refused_without_writing(self):
        self.w.advance(principal(Role.CLINICAL), "DEMO-INCIDENT", "report")
        before = self.w.event_count()
        # Technician acts from a screen that still shows "new".
        with self.assertRaises(StaleState):
            self.w.advance(principal(Role.TECHNICIAN), "DEMO-INCIDENT", "qualify", expected_state="new")
        self.assertEqual(self.w.event_count(), before)
        self.assertEqual(self.incident(Role.TECHNICIAN)["state"], "reported")

    def test_stale_screen_is_reported_even_when_action_no_longer_applies(self):
        self.w.advance(principal(Role.CLINICAL), "DEMO-INCIDENT", "report")
        self.w.advance(principal(Role.TECHNICIAN), "DEMO-INCIDENT", "qualify")
        with self.assertRaises(StaleState):
            self.w.advance(principal(Role.TECHNICIAN), "DEMO-INCIDENT", "qualify", expected_state="reported")

    def test_unauthorised_role_gets_denial_not_state_hint(self):
        with self.assertRaises(PermissionError) as ctx:
            self.w.advance(principal(Role.FINANCE), "DEMO-INCIDENT", "qualify", expected_state="wrong")
        self.assertNotIsInstance(ctx.exception, StaleState)

    def test_history_is_bounded_to_latest_entries(self):
        self.w.advance(principal(Role.CLINICAL), "DEMO-INCIDENT", "report")
        self.w.advance(principal(Role.TECHNICIAN), "DEMO-INCIDENT", "qualify")
        with mock.patch("rcs.demo_workflow.HISTORY_LIMIT", 1), mock.patch("rcs.demo_persistence.HISTORY_LIMIT", 1):
            self.assertEqual([h["action"] for h in self.incident(Role.MANAGER)["history"]], ["qualify"])

    def test_created_ticket_history_starts_with_creation(self):
        event = self.w.create_ticket(principal(Role.OPERATOR))
        task = next(t for t in self.w.task_view(principal(Role.OPERATOR)) if t["resource_id"] == event.resource_id)
        self.assertEqual([h["action"] for h in task["history"]], ["create"])

    def test_without_expected_state_behaviour_is_unchanged(self):
        self.w.advance(principal(Role.CLINICAL), "DEMO-INCIDENT", "report")
        with self.assertRaises(PermissionError):
            self.w.advance(principal(Role.CLINICAL), "DEMO-INCIDENT", "report")


class MemoryWorkflowHistoryTests(WorkflowHistoryMixin, unittest.TestCase):
    def make_workflow(self):
        return DemoWorkflow()


class SQLiteWorkflowHistoryTests(WorkflowHistoryMixin, unittest.TestCase):
    def make_workflow(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        return SQLiteDemoWorkflow(self.tmp.name)

    def test_history_survives_reopen(self):
        self.w.advance(principal(Role.CLINICAL), "DEMO-INCIDENT", "report")
        reopened = SQLiteDemoWorkflow(self.tmp.name)
        task = next(t for t in reopened.task_view(principal(Role.TECHNICIAN)) if t["resource_id"] == "DEMO-INCIDENT")
        self.assertEqual([h["action"] for h in task["history"]], ["report"])

    def test_history_read_is_bounded_and_scoped_with_a_large_log(self):
        import sqlite3
        import rcs.demo_persistence as persistence
        # 600 old events on DEMO-INCIDENT (append-only table: inserts only).
        with self.w._connection() as db:
            db.executemany("INSERT INTO demo_event VALUES (?,?,?,?,?,?,?)",
                           [("t-%04d" % i, "DEMO-INCIDENT", "biomedical_technician", "note", "new", "new",
                             "2026-01-01T00:%02d:%02d+00:00" % (i // 60, i % 60)) for i in range(600)])
            db.commit()
            plan = " ".join(str(tuple(r)) for r in db.execute(
                "EXPLAIN QUERY PLAN SELECT trace_id FROM demo_event WHERE resource_id=? "
                "ORDER BY timestamp_utc DESC, trace_id DESC LIMIT 20", ("DEMO-INCIDENT",)))
        self.assertIn("demo_event_recent", plan)          # indexed, no full scan or sort
        statements, real_connect = [], sqlite3.connect

        def traced(*args, **kwargs):
            connection = real_connect(*args, **kwargs)
            connection.set_trace_callback(statements.append)
            return connection
        with mock.patch.object(persistence.sqlite3, "connect", traced):
            supplier = self.w.task_view(principal(Role.SUPPLIER, "DEMO-SUPPLIER"))
        self.assertNotIn("DEMO-INCIDENT", {t["resource_id"] for t in supplier})
        self.assertFalse([s for s in statements if "FROM demo_event" in s and "DEMO-INCIDENT" in s])  # never read
        statements.clear()
        with mock.patch.object(persistence.sqlite3, "connect", traced):
            manager = next(t for t in self.w.task_view(principal(Role.MANAGER)) if t["resource_id"] == "DEMO-INCIDENT")
        reads = [s for s in statements if "FROM demo_event" in s]
        self.assertTrue(reads and all("WHERE resource_id" in s and "LIMIT" in s for s in reads), reads)
        self.assertEqual(len(manager["history"]), HISTORY_LIMIT)
        self.assertEqual(manager["history"][-1]["timestamp_utc"], "2026-01-01T00:09:59+00:00")


class APIStaleStateAndFreshnessTests(unittest.TestCase):
    def setUp(self):
        self.tokens, identities = make_credentials()
        self.app = validator(make_app(identities))

    def call(self, path, role, body=None):
        env = {}
        setup_testing_defaults(env)
        env.update(PATH_INFO=path, HTTP_HOST="127.0.0.1:8765", REMOTE_ADDR="127.0.0.1", QUERY_STRING="",
                   HTTP_AUTHORIZATION="Bearer " + self.tokens[role.value])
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

    def test_advance_accepts_matching_expected_state(self):
        code, body = self.call("/api/advance", Role.CLINICAL,
                               {"resource_id": "DEMO-INCIDENT", "action": "report", "expected_state": "new"})
        self.assertEqual(code, 200)
        self.assertEqual(body["event"]["after"], "reported")

    def test_advance_refuses_stale_screen_with_409(self):
        self.assertEqual(self.call("/api/advance", Role.CLINICAL,
                                   {"resource_id": "DEMO-INCIDENT", "action": "report"})[0], 200)
        code, body = self.call("/api/advance", Role.TECHNICIAN,
                               {"resource_id": "DEMO-INCIDENT", "action": "qualify", "expected_state": "new"})
        self.assertEqual((code, body), (409, {"error": "stale_state"}))
        tasks = self.call("/api/tasks", Role.TECHNICIAN)[1]["tasks"]
        incident = next(t for t in tasks if t["resource_id"] == "DEMO-INCIDENT")
        self.assertEqual(incident["state"], "reported")
        self.assertEqual([h["action"] for h in incident["history"]], ["report"])

    def test_expected_state_is_validated(self):
        for bad in ("", 7, None, "x" * 81):
            code, body = self.call("/api/advance", Role.CLINICAL,
                                   {"resource_id": "DEMO-INCIDENT", "action": "report", "expected_state": bad})
            self.assertEqual((code, body), (400, {"error": "invalid_request"}), bad)

    def test_client_cannot_inject_history(self):
        code, _ = self.call("/api/advance", Role.CLINICAL,
                            {"resource_id": "DEMO-INCIDENT", "action": "report", "history": []})
        self.assertEqual(code, 400)

    def test_dashboard_reports_server_generation_time(self):
        code, dash = self.call("/api/dashboard", Role.MANAGER)
        self.assertEqual(code, 200)
        stamp = datetime.fromisoformat(dash["generated_at_utc"])
        self.assertIsNotNone(stamp.tzinfo)

    def test_admin_transversal_view_stays_minimal(self):
        self.call("/api/advance", Role.CLINICAL, {"resource_id": "DEMO-INCIDENT", "action": "report"})
        dash = self.call("/api/dashboard", Role.ADMIN)[1]
        for entry in dash["transversal"]["roles"]:
            for task in entry["tasks"]:
                self.assertNotIn("history", task)
                self.assertNotIn("quote_cents", task)


if __name__ == "__main__":
    unittest.main()
