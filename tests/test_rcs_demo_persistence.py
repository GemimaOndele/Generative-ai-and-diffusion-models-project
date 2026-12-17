from contextlib import closing
import http.client
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from wsgiref.simple_server import make_server

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.access_policy import Role
from rcs.demo_api import make_app, make_credentials, QuietHandler
from rcs.demo_persistence import SQLiteDemoWorkflow
from rcs.demo_telemetry import DemoTelemetry


class PersistentPlatformTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store=SQLiteDemoWorkflow(self.temp.name)
        self.tokens,self.identities=make_credentials()

    def principal(self,role):
        from rcs.demo_api import digest
        return self.identities[digest(self.tokens[role.value])]

    def test_persistence_restart_and_audit(self):
        for role,action in [(Role.OPERATOR,"report"),(Role.TECHNICIAN,"qualify"),(Role.MANAGER,"validate"),(Role.TECHNICIAN,"record")]:
            self.store.advance(self.principal(role),"DEMO-INCIDENT",action)
        reopened=SQLiteDemoWorkflow(self.temp.name)
        self.assertEqual(reopened.event_count(),4)
        self.assertEqual(reopened.task_view(self.principal(Role.TECHNICIAN))[0]["state"],"recorded")
        with self.assertRaises(PermissionError):
            reopened.advance(self.principal(Role.TECHNICIAN),"DEMO-INCIDENT","record")
        with closing(sqlite3.connect(reopened.path)) as db:
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(),[])
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM demo_event")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE demo_event SET role='admin'")
        self.assertEqual(reopened.event_count(),4)

    def test_attachment_survives_reopen_and_respects_triage(self):
        import base64
        import struct
        import zlib
        from rcs.ticket_photo import _SIGNATURE, _chunk, normalize_ticket_photo

        png = (_SIGNATURE + _chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
               + _chunk(b"tEXt", b"private\0metadata") + _chunk(b"IDAT", zlib.compress(bytes(4)))
               + _chunk(b"IEND", b""))
        clean = normalize_ticket_photo(base64.b64encode(png).decode())
        self.assertNotIn(b"metadata", clean)
        with self.assertRaises(ValueError):
            normalize_ticket_photo(base64.b64encode(png + b"trailing").decode())
        ticket = self.store.create_ticket(self.principal(Role.CLINICAL), clean).resource_id
        store = SQLiteDemoWorkflow(self.temp.name)
        self.assertEqual(store.ticket_photo(self.principal(Role.OPERATOR), ticket), clean)
        for role in (Role.TECHNICIAN, Role.FINANCE, Role.SUPPLIER, Role.ADMIN, Role.MIDWIFE):
            with self.assertRaises(PermissionError):
                store.ticket_photo(self.principal(role), ticket)
        store.advance(self.principal(Role.OPERATOR), ticket, "triage")
        self.assertEqual(store.ticket_photo(self.principal(Role.TECHNICIAN), ticket), clean)

    def test_first_level_closure_is_limited_to_operator(self):
        ticket = self.store.create_ticket(self.principal(Role.CLINICAL)).resource_id
        for role in (Role.CLINICAL, Role.TECHNICIAN, Role.ADMIN):
            with self.assertRaises(PermissionError):
                self.store.advance(self.principal(role), ticket, "close_first_level")
        event = self.store.advance(self.principal(Role.OPERATOR), ticket, "close_first_level")
        self.assertEqual(event.after, "first_level_closed")
        with self.assertRaises(PermissionError):
            self.store.advance(self.principal(Role.OPERATOR), ticket, "triage")

    def test_new_tickets_require_triage_and_complete_purchase(self):
        ticket = self.store.create_ticket(self.principal(Role.CLINICAL)).resource_id
        other = self.store.create_ticket(self.principal(Role.MIDWIFE)).resource_id
        store = SQLiteDemoWorkflow(self.temp.name)
        with self.assertRaises(PermissionError):
            store.advance(self.principal(Role.TECHNICIAN), ticket, "qualify")
        stages = [
            (Role.OPERATOR, "triage"), (Role.TECHNICIAN, "qualify"),
            (Role.MANAGER, "validate"), (Role.TECHNICIAN, "recommend_replacement"),
            (Role.MANAGER, "propose"), (Role.FINANCE, "financial_approve"),
            (Role.PROCUREMENT, "request_quote"), (Role.SUPPLIER, "submit"),
            (Role.PROCUREMENT, "order"), (Role.SUPPLIER, "ship"),
            (Role.PROCUREMENT, "receive"),
        ]
        for role, action in stages:
            event = store.advance(self.principal(role), ticket, action)
        self.assertEqual(event.after, "received")
        pending = store.task_view(self.principal(Role.OPERATOR))
        self.assertEqual(next(row for row in pending if row["resource_id"] == other)["state"],
                         "awaiting_triage")
        self.assertEqual(store.event_count(), 13)

    def test_parallel_transition_commits_once(self):
        def run():
            try:
                self.store.advance(self.principal(Role.OPERATOR),"DEMO-INCIDENT","report")
                return True
            except PermissionError:
                return False
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(lambda _:run(), range(2))),[False,True])
        self.assertEqual(self.store.event_count(),1)

    def test_refuse_unrelated_database(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/self.store.path.name
            with closing(sqlite3.connect(p)) as db:
                db.execute("CREATE TABLE unrelated (id INTEGER)")
                db.commit()
            with self.assertRaises(ValueError):
                SQLiteDemoWorkflow(d)
            with closing(sqlite3.connect(p)) as db:
                self.assertEqual(db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall(),[("unrelated",)])

    def test_real_http_alert_recovery_trace_and_access(self):
        telemetry=DemoTelemetry()
        with make_server("127.0.0.1",0,make_app(self.identities,self.store,telemetry),handler_class=QuietHandler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            connection=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
            moved=self.store.path.with_suffix(".offline")
            try:
                def call(path,role=None,body=None):
                    headers={"Host":"127.0.0.1:8765"}
                    if role is not None: headers["Authorization"]="Bearer "+self.tokens[role.value]
                    if body is not None:
                        headers["Content-Type"]="application/json"
                        body=json.dumps(body)
                    connection.request("POST" if body else "GET",path,body=body,headers=headers)
                    response=connection.getresponse()
                    return response.status,json.loads(response.read()),response.getheader("X-Request-ID")
                self.assertEqual(call("/healthz")[0],200)
                self.assertEqual(call("/readyz")[0],200)
                code,event,rid=call("/api/advance",Role.OPERATOR,{"resource_id":"DEMO-INCIDENT","action":"report"})
                self.assertEqual(code,200)
                self.assertEqual(call("/api/monitoring",Role.OPERATOR)[0],403)
                before=call("/api/monitoring",Role.ADMIN)[1]
                trace=next(r for r in before["recent_requests"] if r["request_id"]==rid)
                self.assertEqual(trace["event_trace_id"],event["event"]["trace_id"])
                self.store.path.rename(moved)
                for _ in range(3): self.assertEqual(call("/readyz")[0],503)
                self.assertEqual(call("/api/tasks",Role.TECHNICIAN)[0],503)
                self.assertFalse(self.store.path.exists())
                during=call("/api/monitoring",Role.ADMIN)[1]
                self.assertTrue(during["readiness_alert_active"])
                self.assertEqual(during["alerts"][-1]["state"],"OPEN")
                moved.rename(self.store.path)
                self.assertEqual(call("/readyz")[0],200)
                after=call("/api/monitoring",Role.ADMIN)[1]
                self.assertFalse(after["readiness_alert_active"])
                self.assertEqual([x["state"] for x in after["alerts"]],["OPEN","RESOLVED"])
                self.assertEqual(self.store.event_count(),1)
                self.assertTrue(after["p95_ms"]>=0)
                for token in self.tokens.values():
                    self.assertNotIn(token,json.dumps(after))
            finally:
                if moved.exists(): moved.rename(self.store.path)
                connection.close()
                server.shutdown()
                thread.join(timeout=5)

if __name__=="__main__":
    unittest.main()
