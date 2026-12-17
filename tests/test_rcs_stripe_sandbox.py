import unittest
from rcs.access_policy import Principal,Role
from rcs.inventory_demo import Inventory
from rcs.stripe_sandbox import Sandbox

class SandboxTests(unittest.TestCase):
    def test_test_only_and_provider_checks(self):
        inv=Inventory()
        def p(role): return Principal("demo","DEMO",frozenset({"RAD"}),role)
        buyer=p(Role.PROCUREMENT)
        order=inv.submit(buyer,[{"sku":"P-001","quantity":2}])
        ident=order["id"]
        inv.advance(p(Role.FINANCE),ident,"approve")
        calls=[]
        result={"livemode":False,"mode":"payment","status":"open","client_reference_id":ident,"amount_total":7000,"currency":"eur","metadata":{"rcs_scope":"synthetic_sandbox"},"id":"cs_test_abcdefghijklmnop","payment_status":"unpaid","url":"https://checkout.stripe.com/c/pay/cs_test_abcdefghijklmnop"}
        def fake(*args):
            calls.append(args)
            return dict(result)
        self.assertFalse(Sandbox("sk_live_abcdefghijklmnop",fake).configured)
        with self.assertRaises(RuntimeError): Sandbox("",fake).checkout(buyer,inv,ident)
        s=Sandbox("sk_test_abcdefghijklmnop",fake)
        with self.assertRaises(PermissionError): s.checkout(p(Role.FINANCE),inv,ident)
        self.assertEqual(len(calls),0)
        self.assertEqual(s.checkout(buyer,inv,ident)["payment_status"],"unpaid")
        self.assertEqual(calls[-1][2]["line_items[0][price_data][unit_amount]"],"7000")
        result["payment_status"]="paid"
        self.assertFalse(s.checkout(buyer,inv,ident,result["id"])["test_checkout_complete"])
        result["status"]="complete"
        checked=s.checkout(buyer,inv,ident,result["id"])
        self.assertTrue(checked["test_checkout_complete"])
        self.assertFalse(checked["fulfillment"])
        self.assertFalse(s.checkout(buyer,inv,ident)["test_checkout_complete"])
        result["payment_status"]="no_payment_required"
        self.assertFalse(s.checkout(buyer,inv,ident,result["id"])["test_checkout_complete"])
        result["payment_status"]="paid"
        result["mode"]="subscription"
        with self.assertRaises(ValueError): s.checkout(buyer,inv,ident,result["id"])
        result["mode"]="payment"
        result["status"]="unknown"
        with self.assertRaises(ValueError): s.checkout(buyer,inv,ident,result["id"])
        result["status"]="complete"
        result["amount_total"]=7000.0
        with self.assertRaises(ValueError): s.checkout(buyer,inv,ident,result["id"])
        result["amount_total"]=7000
        self.assertEqual(inv.snapshot(buyer)["requests"][0]["state"],"approved")
        result["amount_total"]=1
        with self.assertRaises(ValueError): s.checkout(buyer,inv,ident)
        result["amount_total"]=7000
        result["url"]="https://checkout.stripe.com.evil.example/c/pay/test"
        with self.assertRaises(ValueError): s.checkout(buyer,inv,ident)
        result["url"]="https://checkout.stripe.com/c/pay/test"
        result["livemode"]=True
        with self.assertRaises(ValueError): s.checkout(buyer,inv,ident)

    def test_premium_subscription_test_only(self):
        import hashlib,hmac
        from rcs.stripe_sandbox import PremiumSandbox
        key="sk_test_abcdefghijklmnop"
        price="price_abcdefghijklmnop"
        buyer=Principal("demo","DEMO",frozenset({"RAD"}),Role.CLINICAL)
        other=Principal("other","DEMO",frozenset({"RAD"}),Role.CLINICAL)
        reference=hmac.new(key.encode(),b"premium:demo",hashlib.sha256).hexdigest()
        result={"livemode":False,"mode":"subscription","client_reference_id":reference,
                "metadata":{"rcs_scope":"premium_test_only","rcs_price":price},
                "id":"cs_test_abcdefghijklmnop","payment_status":"unpaid","status":"open",
                "url":"https://checkout.stripe.com/c/pay/cs_test_abcdefghijklmnop"}
        calls=[]
        def fake(*args):
            calls.append(args)
            return dict(result)
        self.assertFalse(PremiumSandbox("sk_live_abcdefghijklmnop",price,fake).configured)
        self.assertFalse(PremiumSandbox(key,"",fake).configured)
        sandbox=PremiumSandbox(key,price,fake)
        opened=sandbox.subscription(buyer)
        self.assertFalse(opened["premium_entitlement"])
        self.assertEqual(calls[-1][2]["mode"],"subscription")
        self.assertEqual(calls[-1][2]["line_items[0][price]"],price)
        result.update(status="complete",payment_status="paid")
        checked=sandbox.subscription(buyer,result["id"])
        self.assertTrue(checked["test_checkout_complete"])
        self.assertFalse(checked["premium_entitlement"])
        with self.assertRaises(ValueError):sandbox.subscription(other,result["id"])
        result["livemode"]=True
        with self.assertRaises(ValueError):sandbox.subscription(buyer,result["id"])
