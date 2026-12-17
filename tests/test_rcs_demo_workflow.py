import sys
from pathlib import Path
import unittest
from dataclasses import replace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.access_policy import Principal, Role
from rcs.demo_workflow import DemoWorkflow

def principal(role, identity="DEMO-USER", service="RAD"):
    return Principal(identity,"DEMO",frozenset({service}),role)

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.w=DemoWorkflow()
    def test_incident_to_intervention(self):
        for role,action in [(Role.CLINICAL,"report"),(Role.TECHNICIAN,"qualify"),(Role.MANAGER,"validate"),(Role.TECHNICIAN,"record")]:
            event=self.w.advance(principal(role),"DEMO-INCIDENT",action)
            self.assertTrue(event.trace_id and event.timestamp_utc)
        self.assertEqual(event.after,"recorded")
        self.assertEqual(self.w.event_count(),4)
        with self.assertRaises(PermissionError):
            self.w.advance(principal(Role.TECHNICIAN),"DEMO-INCIDENT","record")
    def test_replacement_separation(self):
        for role,action in [(Role.MANAGER,"propose"),(Role.FINANCE,"financial_approve"),(Role.PROCUREMENT,"request_quote")]:
            self.w.advance(principal(role),"DEMO-REPLACEMENT",action)
        with self.assertRaises(PermissionError):
            self.w.advance(principal(Role.SUPPLIER,"WRONG"),"DEMO-REPLACEMENT","submit")
        e=self.w.advance(principal(Role.SUPPLIER,"DEMO-SUPPLIER"),"DEMO-REPLACEMENT","submit")
        self.assertEqual(e.after,"submitted")
        self.assertEqual(self.w.event_count(),4)
    def test_out_of_order_wrong_role_scope_revocation(self):
        for p,action in [(principal(Role.FINANCE),"financial_approve"),(principal(Role.ADMIN),"propose"),
                         (principal(Role.MANAGER,service="OTHER"),"propose"),
                         (replace(principal(Role.MANAGER),active=False),"propose")]:
            with self.assertRaises(PermissionError):
                self.w.advance(p,"DEMO-REPLACEMENT",action)
        self.assertEqual(self.w.event_count(),0)
        self.assertEqual(self.w.snapshot(principal(Role.ADMIN)),())
    def test_no_machine_command(self):
        for role in Role:
            with self.assertRaises(PermissionError):
                self.w.advance(principal(role),"DEMO-INCIDENT","operate_machine")
        self.assertEqual(self.w.event_count(),0)
if __name__=="__main__":
    unittest.main()
