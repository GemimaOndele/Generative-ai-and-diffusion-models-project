"""Planning lot integration recipe on a fresh loopback-only CI PostgreSQL instance.

After sql/rcs_demo_postgres_v10_planning.sql, with the restricted runtime role:
synthetic week view, create / assign / reschedule / start / complete through the
API, double booking and stale version refused, append-only trail (no UPDATE or
DELETE for the runtime role), concurrent decisions serialized. Set
RCS_EXPECT_PLANNING_UNAVAILABLE=1 to check instead that a database without the v10
migration answers 503 planning_unavailable while dossiers keep working.
Never point this at the hosted preview database.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import unittest
from urllib.parse import urlsplit
from wsgiref.util import setup_testing_defaults
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rcs.access_policy import Role, Principal
from rcs.demo_api import make_app, make_credentials
from rcs.postgres_demo import PostgresStore, PostgresDemoWorkflow, PostgresInventory

UNAVAILABLE = os.environ.get("RCS_EXPECT_PLANNING_UNAVAILABLE") == "1"


def principal(role):
    return Principal("DEMO-" + role.value, "DEMO", frozenset({"RAD"}), role)


class PostgresPlanningRecipe(unittest.TestCase):
    def setUp(self):
        dsn = os.environ["RCS_TEST_POSTGRES_URL"]
        if urlsplit(dsn).hostname not in {"127.0.0.1", "localhost"}:
            self.fail("recipe requires isolated local PostgreSQL")
        self.store = PostgresStore(dsn, allow_loopback=True)
        self.tokens, identities = make_credentials()
        self.app = make_app(identities, PostgresDemoWorkflow(self.store), inventory=PostgresInventory(self.store))
        today = datetime.now(ZoneInfo("Europe/Paris")).date()
        # A Monday three weeks ahead: inside the horizon, away from other tests' slots.
        self.monday = today + timedelta(days=21 - today.weekday())

    def call(self, path, role, body=None):
        env = {}
        setup_testing_defaults(env)
        env.update(PATH_INFO=path, HTTP_HOST="127.0.0.1:8765", REMOTE_ADDR="127.0.0.1",
                   HTTP_AUTHORIZATION="Bearer " + self.tokens[role.value])
        if body is not None:
            raw = json.dumps(body).encode()
            env.update(REQUEST_METHOD="POST", CONTENT_TYPE="application/json", CONTENT_LENGTH=str(len(raw)))
            env["wsgi.input"] = io.BytesIO(raw)
        status = []
        payload = b"".join(self.app(env, lambda code, headers, exc_info=None: status.append(code)))
        return int(status[0].split()[0]), json.loads(payload)

    def week(self, role, first=None):
        return self.call(f"/api/planning/{(first or self.monday).isoformat()}/7", role)

    @unittest.skipUnless(UNAVAILABLE, "only without the v10 migration")
    def test_without_migration_fails_soft(self):
        self.assertEqual(self.week(Role.MANAGER), (503, {"error": "planning_unavailable"}))
        body = {"action": "assign", "slot_id": "PLAN-2026W50-03", "expected_version": 0, "technician": None}
        self.assertEqual(self.call("/api/planning", Role.MANAGER, body), (503, {"error": "planning_unavailable"}))
        # Dossiers keep working.
        code, _ = self.call("/api/tasks", Role.MANAGER)
        self.assertEqual(code, 200)

    @unittest.skipIf(UNAVAILABLE, "requires the v10 migration")
    def test_lifecycle_conflicts_and_trail(self):
        code, view = self.week(Role.MANAGER)
        self.assertEqual(code, 200)
        self.assertGreaterEqual(len(view["slots"]), 14)
        self.assertFalse(view["automatic_equipment_action"])
        handle = view["technicians"][0]["id"]
        raw = json.dumps(view)   # opaque technician handles only (dossier ids such as DEMO-INCIDENT are not identities)
        for identity in ("DEMO-biomedical", "DEMO-it_admin", "DEMO-NEW-"):
            self.assertNotIn(identity, raw)
        day = self.monday.isoformat()
        pump = next(s for s in view["slots"] if s["kind"] == "correctif" and s["start"].startswith(day))
        code, answer = self.call("/api/planning", Role.MANAGER, {"action": "assign", "slot_id": pump["id"],
                                 "expected_version": pump["version"], "technician": handle})
        self.assertEqual(code, 200, answer)
        self.assertEqual(answer["slot"]["version"], pump["version"] + 1)
        # Double booking with the 08:00 inspection of the same technician.
        code, answer = self.call("/api/planning", Role.MANAGER, {"action": "reschedule", "slot_id": pump["id"],
                                 "expected_version": pump["version"] + 1, "start": day + "T08:00", "minutes": 60})
        self.assertEqual((code, answer["error"], answer["conflicts"][0]["reason"]), (409, "planning_conflict", "technician"))
        # Stale version.
        code, answer = self.call("/api/planning", Role.MANAGER, {"action": "reschedule", "slot_id": pump["id"],
                                 "expected_version": pump["version"], "start": day + "T16:00", "minutes": 60})
        self.assertEqual((code, answer["error"]), (409, "stale_state"))
        code, answer = self.call("/api/planning", Role.MANAGER, {"action": "reschedule", "slot_id": pump["id"],
                                 "expected_version": pump["version"] + 1, "start": day + "T16:00", "minutes": 60})
        self.assertEqual((code, answer["slot"]["start"]), (200, day + "T16:00"))
        # Technician lifecycle; the clinician cannot act.
        self.assertEqual(self.call("/api/planning", Role.CLINICAL, {"action": "start", "slot_id": pump["id"],
                         "expected_version": 2})[0], 403)
        code, answer = self.call("/api/planning", Role.TECHNICIAN, {"action": "start", "slot_id": pump["id"],
                                 "expected_version": 2})
        self.assertEqual((code, answer["slot"]["state"]), (200, "in_progress"))
        code, answer = self.call("/api/planning", Role.TECHNICIAN, {"action": "complete", "slot_id": pump["id"],
                                 "expected_version": 3, "note": "Exercice PostgreSQL"})
        self.assertEqual((code, answer["slot"]["state"]), (200, "done"))
        # Manager-created slot persists across a fresh repository.
        code, created = self.call("/api/planning", Role.MANAGER, {"action": "create", "kind": "preventif",
                                  "equipment_id": "SIM-004", "title": "Exercice PG", "start": day + "T17:00",
                                  "minutes": 60, "technician": None})
        self.assertEqual(code, 200)
        events = PostgresDemoWorkflow(self.store).planning_events()
        self.assertIn(created["slot"]["id"], {e["slot_id"] for e in events})
        history = next(s for s in self.week(Role.MANAGER)[1]["slots"] if s["id"] == pump["id"])["history"]
        self.assertEqual([h["action"] for h in history], ["assign", "reschedule", "start", "complete"])
        # The restricted runtime role cannot rewrite or erase the trail.
        for statement in ("UPDATE demo_planning_event SET data='{}'", "DELETE FROM demo_planning_event"):
            with self.assertRaises(sqlite3.Error):
                with self.store.connection() as db:
                    db.execute(statement)

    @unittest.skipIf(UNAVAILABLE, "requires the v10 migration")
    def test_ai_proposals_and_absences_are_stored(self):
        # The v10 checks accept absences (ABS-*) and dismissed AI proposals (AIP-*).
        code, view = self.week(Role.MANAGER)
        self.assertEqual(code, 200)
        proposals = view["proposals"]
        self.assertTrue(proposals and all(p["basis"]["clinical_failure_probability"] is None for p in proposals))
        day = (self.monday + timedelta(days=2)).isoformat()
        code, answer = self.call("/api/planning", Role.MANAGER, {"action": "accept_proposal", "proposal_id": proposals[0]["id"],
                                 "start": day + "T16:00", "technician": None})
        self.assertEqual((code, answer["slot"]["origin"]), (200, "ai_accepted"), answer)
        if len(proposals) > 1:
            code, answer = self.call("/api/planning", Role.MANAGER, {"action": "dismiss_proposal",
                                     "proposal_id": proposals[1]["id"], "reason": "Exercice PostgreSQL"})
            self.assertEqual((code, answer["dismissed"]), (200, proposals[1]["id"]), answer)
        code, answer = self.call("/api/planning", Role.TECHNICIAN, {"action": "absence", "start": day + "T18:00", "minutes": 60})
        self.assertEqual((code, answer["slot"]["kind"]), (200, "absence"), answer)
        stored = {e["action"] for e in PostgresDemoWorkflow(self.store).planning_events()}
        self.assertTrue({"create", "absence"} <= stored, stored)

    @unittest.skipIf(UNAVAILABLE, "requires the v10 migration")
    def test_concurrent_decisions_are_serialized(self):
        code, view = self.week(Role.MANAGER, self.monday + timedelta(days=7))
        target = next(s for s in view["slots"] if s["kind"] == "predictif" and s["technician"] is None)
        handle = view["technicians"][0]["id"]

        def assign(_):
            code, answer = self.call("/api/planning", Role.MANAGER, {"action": "assign", "slot_id": target["id"],
                                     "expected_version": target["version"], "technician": handle})
            return "ok" if code == 200 else answer["error"]
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(assign, range(2))), ["ok", "stale_state"])


if __name__ == "__main__":
    unittest.main()
