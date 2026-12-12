"""Planification de maintenance: rules, append-only storage and API.

Synthetic demo only: a computed weekly plan plus human decisions. Checks who may
see and change what, double-booking detection, optimistic concurrency, the
append-only trail (SQLite triggers) and the API presentation (opaque technician
handles, no internal identity, no history for non-technical roles).
"""
import io
import json
import sqlite3
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from wsgiref.util import setup_testing_defaults

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rcs import maintenance_planning as planning  # noqa: E402
from rcs.access_policy import Principal, Role  # noqa: E402
from rcs.demo_api import make_app, make_credentials, PLANNING_TZ  # noqa: E402
from rcs.demo_persistence import SQLiteDemoWorkflow  # noqa: E402
from rcs.demo_workflow import DemoWorkflow  # noqa: E402

TECH = "DEMO-biomedical_technician"
OTHER = "DEMO-NEW-0123456789ab"
TODAY = date(2026, 12, 14)  # a Monday
MONDAY = TODAY


def principal(role, identity=None):
    return Principal(identity or "DEMO-" + role.value, "DEMO", frozenset({"RAD"}), role)


class PlanRules(unittest.TestCase):
    def test_synthetic_week_is_deterministic_and_typed(self):
        week = planning.fold([], MONDAY, 7)
        self.assertEqual(len(week), len(planning.TEMPLATE))
        self.assertEqual(week, planning.fold([], MONDAY, 7))
        self.assertTrue({s["kind"] for s in week} == set(planning.KINDS))
        self.assertTrue(all(s["origin"] == "synthetic_plan" and s["version"] == 0 for s in week))
        self.assertEqual(planning.fold([], MONDAY + timedelta(days=5), 2), [])  # weekend
        for slot in week:
            self.assertEqual(planning.template_slot(slot["id"]), slot)

    def test_visibility_by_role(self):
        week = planning.fold([], MONDAY, 7)
        count = lambda role: sum(planning.visible_slot(principal(role), s) for s in week)  # noqa: E731
        self.assertEqual(count(Role.MANAGER), len(week))
        self.assertEqual(count(Role.TECHNICIAN), len(week))
        self.assertTrue(0 < count(Role.CLINICAL) < len(week))
        self.assertTrue(all(planning.DEVICE[s["equipment_id"]]["service"] == "Radiologie"
                            for s in week if planning.visible_slot(principal(Role.CLINICAL), s)))
        self.assertTrue(all(s["kind"] == "stock" for s in week if planning.visible_slot(principal(Role.PROCUREMENT), s)))
        for role in (Role.FINANCE, Role.SUPPLIER):
            self.assertFalse(planning.can_view(principal(role)))

    def decide(self, p, events, **request):
        return planning.decide(p, events, request, {TECH, OTHER}, TODAY)

    def test_only_manager_creates_and_inputs_are_bounded(self):
        req = dict(action="create", kind="preventif", equipment_id="SIM-004", title="Contrôle annuel IRM",
                   start="2026-12-16T15:00", minutes=60, technician=OTHER)
        for role in Role:
            if role != Role.MANAGER:
                with self.assertRaises(PermissionError):
                    self.decide(principal(role), [], **req)
        event = self.decide(principal(Role.MANAGER), [], **req)
        self.assertRegex(event["slot_id"], r"^SLOT-[0-9a-f]{12}$")
        bad = [dict(kind="repair"), dict(equipment_id="SIM-999"), dict(start="2026-12-16T15:10"),
               dict(start="2026-12-16T19:30"), dict(minutes=500), dict(minutes=50), dict(title="x"),
               dict(technician="DEMO-unknown"), dict(start="2028-01-03T10:00"), dict(kind="preventif", equipment_id=None)]
        for change in bad:
            with self.assertRaises(ValueError, msg=change):
                self.decide(principal(Role.MANAGER), [], **dict(req, **change))

    def test_double_booking_is_refused(self):
        # The synthetic Monday 10:00 IRM slot is assigned to TECH.
        with self.assertRaises(planning.PlanningConflict) as caught:
            self.decide(principal(Role.MANAGER), [], action="create", kind="correctif", equipment_id="SIM-006",
                        title="Panne pompe", start="2026-12-14T11:00", minutes=60, technician=TECH)
        self.assertEqual(caught.exception.detail["conflicts"][0]["reason"], "technician")
        with self.assertRaises(planning.PlanningConflict):
            self.decide(principal(Role.MANAGER), [], action="create", kind="correctif", equipment_id="SIM-004",
                        title="Panne IRM", start="2026-12-14T11:00", minutes=30, technician=OTHER)

    def test_lifecycle_with_versions_and_history(self):
        slot_id = planning.fold([], MONDAY, 1)[1]["id"]          # Monday 10:00 IRM, TECH
        manager, tech, other = principal(Role.MANAGER), principal(Role.TECHNICIAN, TECH), principal(Role.TECHNICIAN, OTHER)
        events = [self.decide(manager, [], action="reschedule", slot_id=slot_id, expected_version=0,
                              start="2026-12-15T15:00", minutes=90)]
        with self.assertRaises(planning.PlanningConflict) as stale:
            self.decide(manager, events, action="cancel", slot_id=slot_id, expected_version=0, reason="doublon")
        self.assertEqual(stale.exception.code, "stale_state")
        with self.assertRaises(PermissionError):
            self.decide(other, events, action="start", slot_id=slot_id, expected_version=1)
        with self.assertRaises(PermissionError):      # complete requires a prior start
            self.decide(tech, events, action="complete", slot_id=slot_id, expected_version=1)
        events.append(self.decide(tech, events, action="start", slot_id=slot_id, expected_version=1))
        events.append(self.decide(tech, events, action="complete", slot_id=slot_id, expected_version=2, note="RAS"))
        slot = next(s for s in planning.fold(events) if s["id"] == slot_id)
        self.assertEqual((slot["state"], slot["start"], slot["version"], slot["note"]), ("done", "2026-12-15T15:00", 3, "RAS"))
        self.assertEqual([h["action"] for h in slot["history"]], ["reschedule", "start", "complete"])
        self.assertEqual(slot["history"][0]["data"]["previous_start"], "2026-12-14T10:00")
        self.assertEqual(planning.allowed_actions(manager, slot), [])
        # The moved occurrence leaves Monday and appears on Tuesday.
        self.assertNotIn(slot_id, [s["id"] for s in planning.fold(events, MONDAY, 1)])
        self.assertIn(slot_id, [s["id"] for s in planning.fold(events, MONDAY + timedelta(days=1), 1)])


class StorageMixin:
    def test_decide_appends_and_reads_back(self):
        manager = principal(Role.MANAGER)
        slot_id = planning.fold([], MONDAY, 1)[0]["id"]
        event = self.w.planning_decide(lambda ev: planning.decide(
            manager, ev, {"action": "cancel", "slot_id": slot_id, "expected_version": 0, "reason": "équipement prêté"},
            {TECH}, TODAY))
        self.assertEqual(self.w.planning_events(), [event])
        with self.assertRaises(planning.PlanningConflict):
            self.w.planning_decide(lambda ev: planning.decide(
                manager, ev, {"action": "cancel", "slot_id": slot_id, "expected_version": 0, "reason": "doublon"},
                {TECH}, TODAY))
        self.assertEqual(len(self.w.planning_events()), 1)


class MemoryStorage(StorageMixin, unittest.TestCase):
    def setUp(self):
        self.w = DemoWorkflow()


class SQLiteStorage(StorageMixin, unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.w = SQLiteDemoWorkflow(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def test_trail_is_append_only(self):
        self.test_decide_appends_and_reads_back()
        db = sqlite3.connect(self.w.path)
        for statement in ("UPDATE demo_planning_event SET action='create'", "DELETE FROM demo_planning_event"):
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(statement)
        db.close()
        reopened = SQLiteDemoWorkflow(self.dir.name)
        self.assertEqual(len(reopened.planning_events()), 1)


class PlanningApi(unittest.TestCase):
    def setUp(self):
        self.tokens, identities = make_credentials()
        self.dir = tempfile.TemporaryDirectory()
        self.workflow = SQLiteDemoWorkflow(self.dir.name)
        self.app = make_app(identities, self.workflow)

    def tearDown(self):
        self.dir.cleanup()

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
        payload = b"".join(response)
        return int(status[0].split()[0]), json.loads(payload)

    def monday(self):
        from datetime import datetime
        today = datetime.now(PLANNING_TZ).date()
        return today - timedelta(days=today.weekday()), today

    def test_week_view_by_role(self):
        monday, _ = self.monday()
        path = "/api/planning/" + monday.isoformat() + "/7"
        code, manager = self.call(path, Role.MANAGER)
        self.assertEqual(code, 200)
        self.assertEqual(len(manager["slots"]), len(planning.TEMPLATE))
        self.assertTrue(manager["can_create"] and manager["technicians"])
        self.assertFalse(manager["automatic_equipment_action"])
        raw = json.dumps(manager)
        self.assertNotIn(TECH, raw)          # opaque handles only
        code, clinical = self.call(path, Role.CLINICAL)
        self.assertEqual(code, 200)
        self.assertTrue(clinical["slots"] and all("history" not in s for s in clinical["slots"]))
        self.assertFalse(clinical["can_create"] or clinical["technicians"])
        for role in (Role.FINANCE, Role.SUPPLIER):
            self.assertEqual(self.call(path, role)[0], 403)
        for bad in ("/api/planning/2026-13-01/7", "/api/planning/" + monday.isoformat() + "/60", "/api/planning/x"):
            self.assertEqual(self.call(bad, Role.MANAGER)[0], 400)

    def test_create_assign_and_complete_through_the_api(self):
        monday, today = self.monday()
        day = max(today, monday) + timedelta(days=1)
        _, view = self.call("/api/planning/" + monday.isoformat() + "/7", Role.MANAGER)
        tech = view["technicians"][0]["id"]
        code, created = self.call("/api/planning", Role.MANAGER, {
            "action": "create", "kind": "correctif", "equipment_id": "SIM-008", "title": "Remplacement capteur",
            "start": day.isoformat() + "T17:00", "minutes": 60, "technician": None})
        self.assertEqual(code, 200, created)
        slot = created["slot"]
        self.assertEqual((slot["state"], slot["technician"], slot["actions"]), ("planned", None, ["reschedule", "assign", "cancel"]))
        code, assigned = self.call("/api/planning", Role.MANAGER, {"action": "assign", "slot_id": slot["id"],
                                                                    "expected_version": 1, "technician": tech})
        self.assertEqual(code, 200, assigned)
        self.assertEqual(self.call("/api/planning", Role.MANAGER, {"action": "assign", "slot_id": slot["id"],
                                                                  "expected_version": 1, "technician": None})[0], 409)
        # Completing without starting is refused and writes nothing.
        before = len(self.workflow.planning_events())
        self.assertEqual(self.call("/api/planning", Role.TECHNICIAN, {"action": "complete", "slot_id": slot["id"],
                                   "expected_version": 2, "note": "Trop tôt"}), (403, {"error": "operation_denied"}))
        self.assertEqual(len(self.workflow.planning_events()), before)
        code, started = self.call("/api/planning", Role.TECHNICIAN, {"action": "start", "slot_id": slot["id"],
                                                                    "expected_version": 2})
        self.assertEqual((code, started["slot"]["actions"]), (200, ["complete"]))
        code, done = self.call("/api/planning", Role.TECHNICIAN, {"action": "complete", "slot_id": slot["id"],
                                                                 "expected_version": 3, "note": "Capteur remplacé"})
        self.assertEqual(code, 200, done)
        self.assertEqual(done["slot"]["state"], "done")
        self.assertEqual([h["action"] for h in done["slot"]["history"]], ["create", "assign", "start", "complete"])
        self.assertEqual(self.call("/api/planning", Role.CLINICAL, {"action": "create", "kind": "stock", "title": "x"})[0], 403)
        self.assertEqual(self.call("/api/planning", Role.MANAGER, {"action": "create", "unexpected": 1})[0], 400)


if __name__ == "__main__":
    unittest.main()
