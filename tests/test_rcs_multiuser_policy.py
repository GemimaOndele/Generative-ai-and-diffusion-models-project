from dataclasses import replace
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rcs.access_policy import Principal, Resource, Role, allowed


class PolicyTests(unittest.TestCase):
    def principal(self, role, identity="fictional-user"):
        return Principal(identity, "DEMO-HOSPITAL", frozenset({"RAD"}), role)

    def resource(self, kind, state, **kwargs):
        return replace(Resource("DEMO-HOSPITAL", "RAD", "DEMO-1", kind, state), **kwargs)

    def test_staff_report_not_validate(self):
        for role in (Role.CLINICAL, Role.OPERATOR, Role.MIDWIFE):
            p = self.principal(role)
            self.assertTrue(allowed(p, "report", self.resource("incident", "new")))
            self.assertFalse(allowed(p, "validate", self.resource("incident", "qualified")))

    def test_technical_financial_procurement_separation(self):
        tech = self.principal(Role.TECHNICIAN)
        manager = self.principal(Role.MANAGER)
        finance = self.principal(Role.FINANCE)
        buyer = self.principal(Role.PROCUREMENT)
        self.assertTrue(allowed(tech, "qualify", self.resource("incident", "reported")))
        self.assertFalse(allowed(tech, "qualify", self.resource("incident", "qualified")))
        self.assertTrue(allowed(manager, "validate", self.resource("incident", "qualified")))
        self.assertFalse(allowed(manager, "financial_approve", self.resource("replacement", "technical_approved")))
        self.assertTrue(allowed(finance, "financial_approve", self.resource("replacement", "technical_approved")))
        self.assertFalse(allowed(finance, "financial_approve", self.resource("replacement", "proposed")))
        self.assertTrue(allowed(buyer, "request_quote", self.resource("replacement", "financial_approved")))
        self.assertFalse(allowed(buyer, "request_quote", self.resource("replacement", "technical_approved")))

    def test_scope_and_revocation(self):
        p = self.principal(Role.TECHNICIAN)
        r = self.resource("equipment", "active")
        self.assertTrue(allowed(p, "view", r))
        self.assertFalse(allowed(p, "view", replace(r, service="NEONATAL")))
        self.assertFalse(allowed(p, "view", replace(r, organisation="OTHER")))
        self.assertFalse(allowed(replace(p, active=False), "view", r))

    def test_supplier_explicit_assignment(self):
        p = self.principal(Role.SUPPLIER, "SUPPLIER-DEMO")
        r = self.resource("quote", "requested", supplier_identity="SUPPLIER-DEMO")
        self.assertTrue(allowed(p, "submit", r))
        self.assertFalse(allowed(p, "submit", replace(r, supplier_identity="OTHER")))
        self.assertFalse(allowed(p, "view", replace(r, supplier_identity=None)))
        self.assertFalse(allowed(p, "view", self.resource("equipment", "active")))

    def test_admin_not_business_and_unknown_actions_denied(self):
        p = self.principal(Role.ADMIN)
        self.assertTrue(allowed(p, "manage", self.resource("identity", "active")))
        self.assertFalse(allowed(p, "validate", self.resource("incident", "qualified")))
        for role in Role:
            self.assertFalse(allowed(self.principal(role), "operate_machine", self.resource("equipment", "active")))
            self.assertFalse(allowed(self.principal(role), "automatic_purchase", self.resource("replacement", "financial_approved")))
        self.assertFalse(allowed(None, "view", self.resource("equipment", "active")))
        self.assertFalse(allowed(replace(p, role="admin"), "manage", self.resource("identity", "active")))

if __name__ == "__main__":
    unittest.main()
