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
from datetime import date, datetime, timedelta
from pathlib import Path
from wsgiref.util import setup_testing_defaults

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rcs import maintenance_planning as planning  # noqa: E402
from rcs.access_policy import Principal, Role  # noqa: E402
from rcs.demo_api import make_app, make_credentials, PLANNING_TZ  # noqa: E402
from rcs.demo_persistence import SQLiteDemoWorkflow  # noqa: E402
from rcs.demo_workflow import DemoWorkflow  # noqa: E402
from rcs.equipment_monitor import replay  # noqa: E402
from rcs.inventory_demo import ITEMS  # noqa: E402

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


NOW = datetime(2026, 12, 14, 7, 0)   # Monday morning, before the bookable window
STOCK = [{"sku": i[0], "label": i[1], "family": i[2], "quantity": i[3], "minimum": i[4]} for i in ITEMS]


class AiProposals(unittest.TestCase):
    """Slots suggested from the synthetic replay alerts and forecast, validated by a human."""
    def setUp(self):
        self.devices = replay(principal(Role.MANAGER), 7)["devices"]
        self.ctx = {"now": NOW, "devices": self.devices, "stock": STOCK, "dossiers": {"DEMO-INCIDENT"}}

    def proposals(self, events=()):
        return planning.proposals(self.devices, list(events), {TECH, OTHER}, NOW, STOCK)

    def decide(self, p, events, **request):
        return planning.decide(p, events, request, {TECH, OTHER}, TODAY, self.ctx)

    def test_signals_become_typed_proposals_without_double_booking(self):
        found, covered = self.proposals()
        by_device = {p["equipment_id"]: p for p in found}
        self.assertEqual(by_device["SIM-001"]["kind"], "correctif")        # red replay status
        self.assertEqual(by_device["SIM-005"]["kind"], "controle")         # signal missing
        self.assertEqual(by_device["SIM-004"]["kind"], "predictif")        # orange
        self.assertNotIn("SIM-002", by_device)                             # green, green forecast
        # SIM-006 is red but the synthetic plan already holds a corrective slot today: synchronized.
        self.assertEqual([c for c in covered if c["equipment_id"] == "SIM-006"][0]["reason"], "already_planned")
        for p in found:
            self.assertEqual(p["origin"], "ai_proposal")
            self.assertIsNone(p["basis"]["clinical_failure_probability"])
            self.assertEqual(p["basis"]["source"], "synthetic_replay_not_live")
            self.assertRegex(p["id"], r"^AIP-SIM-\d{3}-2026W51$")
        # Each proposal fits the plan and the proposals do not overlap each other.
        placed = []
        week = planning.fold([], TODAY, 7)
        for p in found:
            candidate = dict(p, id="x")
            self.assertEqual(planning.conflicts(week + placed, candidate), [], p)
            placed.append(dict(p, state="planned"))
        self.assertEqual([x["sku"] for x in by_device["SIM-001"]["parts"]], ["P-001"])  # respirator filter in stock

    def test_late_evening_proposals_move_to_the_next_working_day(self):
        # 18:30 on Monday: a 90-minute corrective no longer fits before 20:00 today.
        late = datetime(2026, 12, 14, 18, 30)
        found, _ = planning.proposals(self.devices, [], {TECH, OTHER}, late, STOCK)
        self.assertTrue(found)
        for p in found:
            self.assertFalse(p["no_capacity"], p)
            start = datetime.fromisoformat(p["start"])
            self.assertGreaterEqual(start, late)
            self.assertLessEqual(start.hour * 60 + start.minute + p["minutes"], planning.DAY_END)
        red = next(p for p in found if p["equipment_id"] == "SIM-001")
        self.assertEqual(red["start"][:10], "2026-12-15")
        # Friday evening: the next working day is Monday.
        friday = datetime(2026, 12, 18, 19, 0)
        self.assertEqual(planning._working_days(friday.date(), 1, friday, 90), [date(2026, 12, 21)])
        # Early enough, today still counts.
        self.assertEqual(planning._working_days(NOW.date(), 1, NOW, 90), [NOW.date()])

    def test_only_the_manager_validates_and_the_trail_keeps_the_basis(self):
        pid = self.proposals()[0][0]["id"]
        for role in Role:
            if role != Role.MANAGER:
                with self.assertRaises(PermissionError):
                    self.decide(principal(role), [], action="accept_proposal", proposal_id=pid)
        event = self.decide(principal(Role.MANAGER), [], action="accept_proposal", proposal_id=pid,
                            dossier_id="DEMO-INCIDENT")
        self.assertEqual((event["action"], event["data"]["origin"], event["data"]["proposal_id"]), ("create", "ai_accepted", pid))
        slot = planning.fold([event])[0]
        self.assertEqual((slot["origin"], slot["dossier_id"]), ("ai_accepted", "DEMO-INCIDENT"))
        self.assertEqual(slot["basis"]["rule"], "status_red")
        found, covered = self.proposals([event])
        self.assertNotIn(pid, [p["id"] for p in found])
        self.assertIn(pid, [c["proposal_id"] for c in covered])
        with self.assertRaises(planning.PlanningConflict) as caught:   # already handled
            self.decide(principal(Role.MANAGER), [event], action="accept_proposal", proposal_id=pid)
        self.assertEqual(caught.exception.code, "proposal_unavailable")
        with self.assertRaises(ValueError):
            self.decide(principal(Role.MANAGER), [], action="accept_proposal", proposal_id=pid, dossier_id="DEMO-OTHER")
        with self.assertRaises(ValueError):
            self.decide(principal(Role.MANAGER), [], action="accept_proposal", proposal_id="SIM-001")

    def test_dismissal_needs_a_reason_and_hides_the_proposal_for_the_week(self):
        pid = self.proposals()[0][0]["id"]
        with self.assertRaises(ValueError):
            self.decide(principal(Role.MANAGER), [], action="dismiss_proposal", proposal_id=pid)
        event = self.decide(principal(Role.MANAGER), [], action="dismiss_proposal", proposal_id=pid,
                            reason="Déjà vérifié sur place")
        self.assertEqual(planning.fold([event]), [])          # a dismissal never creates a slot
        self.assertIn(pid, [c["proposal_id"] for c in self.proposals([event])[1] if c["reason"] == "dismissed"])

    def test_non_technical_roles_get_no_proposal(self):
        for role in Role:
            self.assertEqual(planning.can_see_proposals(principal(role)),
                             role in {Role.ADMIN, Role.MANAGER, Role.TECHNICIAN})


class Availability(unittest.TestCase):
    def decide(self, p, events, **request):
        return planning.decide(p, events, request, {TECH, OTHER}, TODAY)

    def test_absence_blocks_bookings_and_stays_private(self):
        manager = principal(Role.MANAGER)
        # TECH holds the synthetic Monday 10:00-12:00 IRM slot.
        with self.assertRaises(planning.PlanningConflict) as caught:
            self.decide(manager, [], action="absence", technician=TECH, start="2026-12-14T11:00", minutes=60)
        self.assertEqual(caught.exception.detail["conflicts"][0]["reason"], "absence")
        absence = self.decide(manager, [], action="absence", technician=TECH, start="2026-12-14T15:00", minutes=120)
        self.assertRegex(absence["slot_id"], r"^ABS-[0-9a-f]{12}$")
        with self.assertRaises(planning.PlanningConflict) as caught:
            self.decide(manager, [absence], action="create", kind="correctif", equipment_id="SIM-008",
                        title="Capteur", start="2026-12-14T16:00", minutes=30, technician=TECH)
        self.assertEqual(caught.exception.detail["conflicts"][0]["reason"], "absence")
        slot = planning.fold([absence])[0]
        self.assertTrue(planning.visible_slot(principal(Role.TECHNICIAN), slot))
        self.assertFalse(planning.visible_slot(principal(Role.TECHNICIAN, OTHER), slot))
        for role in (Role.CLINICAL, Role.OPERATOR, Role.MIDWIFE, Role.PROCUREMENT):
            self.assertFalse(planning.visible_slot(principal(role), slot))
        self.assertEqual(planning.allowed_actions(principal(Role.TECHNICIAN), slot), ["cancel"])
        self.assertEqual(planning.allowed_actions(principal(Role.TECHNICIAN, OTHER), slot), [])
        # A technician declares only their own unavailability.
        own = self.decide(principal(Role.TECHNICIAN, OTHER), [], action="absence", start="2026-12-15T16:00", minutes=60)
        self.assertEqual(own["data"]["technician"], OTHER)
        with self.assertRaises(PermissionError):
            self.decide(principal(Role.TECHNICIAN, OTHER), [], action="absence", technician=TECH,
                        start="2026-12-15T16:00", minutes=60)
        with self.assertRaises(PermissionError):
            self.decide(principal(Role.CLINICAL), [], action="absence", technician=TECH, start="2026-12-15T16:00", minutes=60)


class Reminders(unittest.TestCase):
    def test_reminder_late_start_and_overdue(self):
        week = planning.fold([], TODAY, 7)
        at = lambda when: {(a["slot_id"], a["type"]) for a in planning.alerts(week, when)}  # noqa: E731
        first = week[0]                               # Monday 08:00, 60 min
        self.assertIn((first["id"], "reminder"), at(datetime(2026, 12, 13, 9, 0)))
        self.assertNotIn(first["id"], {s for s, _ in at(datetime(2026, 12, 12, 7, 0))})
        # An untouched fictional slot never raises a delay; once someone acted on it, it does.
        self.assertNotIn(first["id"], {s for s, _ in at(datetime(2026, 12, 14, 8, 15))})
        assigned = planning.apply(first, {"action": "assign", "role": "x", "actor": "y", "timestamp_utc": "t", "data": {"technician": OTHER}})
        self.assertEqual(planning.alerts([assigned], datetime(2026, 12, 14, 8, 15))[0]["type"], "late_start")
        started = planning.apply(first, {"action": "start", "role": "x", "actor": "y", "timestamp_utc": "t", "data": {}})
        late = planning.alerts([started], datetime(2026, 12, 14, 9, 30))
        self.assertEqual(late[0]["type"], "overdue")
        done = planning.apply(started, {"action": "complete", "role": "x", "actor": "y", "timestamp_utc": "t", "data": {}})
        self.assertEqual(planning.alerts([done], datetime(2026, 12, 14, 9, 30)), [])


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


    def test_manager_can_remove_assignment_reassign_and_cancel(self):
        monday, _ = self.monday()
        day = monday + timedelta(days=14)
        _, view = self.call("/api/planning/" + day.isoformat() + "/1", Role.MANAGER)
        tech = view["technicians"][0]["id"]
        path = "/api/planning"
        code, result = self.call(path, Role.MANAGER, {
            "action": "create", "kind": "correctif", "equipment_id": "SIM-008",
            "title": "Créneau de recette", "start": day.isoformat() + "T17:00",
            "minutes": 60, "technician": tech})
        self.assertEqual(code, 200, result)
        slot = result["slot"]
        remove = {"action": "assign", "slot_id": slot["id"],
                  "expected_version": slot["version"], "technician": None}
        before = len(self.workflow.planning_events())
        for role in (Role.ADMIN, Role.TECHNICIAN, Role.CLINICAL, Role.PROCUREMENT):
            self.assertEqual(self.call(path, role, remove)[0], 403)
        self.assertEqual(len(self.workflow.planning_events()), before)
        code, result = self.call(path, Role.MANAGER, remove)
        self.assertEqual(code, 200, result)
        slot = result["slot"]
        self.assertIsNone(slot["technician"])
        self.assertEqual(slot["state"], "planned")
        self.assertEqual(self.call(path, Role.TECHNICIAN, {
            "action": "start", "slot_id": slot["id"],
            "expected_version": slot["version"]})[0], 403)
        code, result = self.call(path, Role.MANAGER,
                                 dict(remove, expected_version=slot["version"], technician=tech))
        self.assertEqual(code, 200, result)
        slot = result["slot"]
        cancel = {"action": "cancel", "slot_id": slot["id"],
                  "expected_version": slot["version"], "reason": "Recette fictive annulée"}
        before = len(self.workflow.planning_events())
        self.assertEqual(self.call(path, Role.TECHNICIAN, cancel)[0], 403)
        self.assertEqual(self.call(path, Role.MANAGER, dict(cancel, reason=""))[0], 400)
        self.assertEqual(len(self.workflow.planning_events()), before)
        code, result = self.call(path, Role.MANAGER, cancel)
        self.assertEqual(code, 200, result)
        self.assertEqual(result["slot"]["state"], "cancelled")
        self.assertEqual(result["slot"]["actions"], [])
        self.assertEqual([h["action"] for h in result["slot"]["history"]],
                         ["create", "assign", "assign", "cancel"])

    def test_proposals_absences_and_alerts_through_the_api(self):
        monday, today = self.monday()
        path = "/api/planning/" + monday.isoformat() + "/7"
        code, manager = self.call(path, Role.MANAGER)
        self.assertEqual(code, 200)
        self.assertTrue(manager["proposals"] and all(p["origin"] == "ai_proposal" for p in manager["proposals"]))
        self.assertTrue(manager["availability"] and "alerts" in manager and manager["can_declare_absence"])
        self.assertNotIn(TECH, json.dumps(manager))
        _, tech = self.call(path, Role.TECHNICIAN)
        self.assertTrue(tech["proposals"] and not any(p["can_decide"] for p in tech["proposals"]))
        self.assertEqual(tech["availability"], [])
        for role in (Role.CLINICAL, Role.OPERATOR, Role.MIDWIFE, Role.PROCUREMENT):
            code, view = self.call(path, role)
            self.assertEqual((code, view["proposals"], view["availability"]), (200, [], []), role)
        proposal = manager["proposals"][0]
        later = monday + timedelta(days=14)
        body = {"action": "accept_proposal", "proposal_id": proposal["id"], "start": later.isoformat() + "T16:00",
                "technician": None}
        for role in Role:
            if role != Role.MANAGER:
                self.assertIn(self.call("/api/planning", role, body)[0], {403}, role)
        code, accepted = self.call("/api/planning", Role.MANAGER, body)
        self.assertEqual(code, 200, accepted)
        self.assertEqual((accepted["slot"]["origin"], accepted["slot"]["proposal_id"]), ("ai_accepted", proposal["id"]))
        self.assertEqual(self.call("/api/planning", Role.MANAGER, body)[1]["error"], "proposal_unavailable")
        absence = {"action": "absence", "start": later.isoformat() + "T17:30", "minutes": 60}
        code, own = self.call("/api/planning", Role.TECHNICIAN, absence)
        self.assertEqual((code, own["slot"]["kind"]), (200, "absence"), own)
        self.assertEqual(self.call("/api/planning", Role.CLINICAL, absence)[0], 403)

    def test_decisions_survive_a_new_session_and_a_restart(self):
        monday, _ = self.monday()
        later = monday + timedelta(days=14)
        code, created = self.call("/api/planning", Role.MANAGER, {
            "action": "create", "kind": "preventif", "equipment_id": "SIM-002", "title": "Révision incubateur",
            "start": later.isoformat() + "T16:00", "minutes": 60, "technician": None})
        self.assertEqual(code, 200, created)
        # New credentials = logout and login again; new workflow object = server restart on the same data.
        self.tokens, identities = make_credentials()
        self.app = make_app(identities, SQLiteDemoWorkflow(self.dir.name))
        code, view = self.call("/api/planning/" + later.isoformat() + "/1", Role.MANAGER)
        self.assertEqual(code, 200)
        self.assertIn(created["slot"]["id"], [s["id"] for s in view["slots"]])


if __name__ == "__main__":
    unittest.main()
