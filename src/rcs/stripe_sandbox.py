"""Optional Stripe-hosted test checkout, no real payments, no fulfillment.
Never accepts a live credential or card data. No dependency or secret in Git.
"""
import json
import re
import hashlib
import hmac
import secrets
from urllib.parse import urlencode,urlsplit
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from .access_policy import Role

ORIGIN="https://robotcare-sentinel.onrender.com"
API="https://api.stripe.com/v1/checkout/sessions"
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

class Sandbox:
    def __init__(self,key="",transport=None):
        self.key=key if isinstance(key,str) and re.fullmatch(r"(?:sk|rk)_test_[A-Za-z0-9_]{12,200}",key) else None
        self.transport=transport or self._call

    @property
    def configured(self): return self.key is not None

    def _call(self,method,path,fields=None,idempotency=None):
        headers={"Authorization":"Bearer "+self.key,"Accept":"application/json"}
        if idempotency: headers["Idempotency-Key"]=idempotency
        data=urlencode(fields).encode() if fields is not None else None
        if data is not None: headers["Content-Type"]="application/x-www-form-urlencoded"
        req=Request(API+path,method=method,headers=headers,data=data)
        with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=10) as r:
            raw=r.read(65537)
        if len(raw)>65536: raise ValueError("provider response too large")
        return json.loads(raw)

    def checkout(self,principal,inventory,ident,session=None):
        if not principal.active or principal.role!=Role.PROCUREMENT or principal.organisation!="DEMO" or "RAD" not in principal.services:
            raise PermissionError("operation denied")
        if not self.configured: raise RuntimeError("sandbox not configured")
        if not isinstance(ident,str) or not re.fullmatch(r"ACH-[0-9A-F]{12}",ident):
            raise ValueError("invalid order")
        order=next((x for x in inventory.snapshot(principal)["requests"] if x["id"]==ident),None)
        if order is None or order["state"]!="approved":
            raise ValueError("approved order required")
        amount=order["total_cents"]
        if type(amount) is not int or not 50<=amount<=100_000_000: raise ValueError("invalid amount")
        if session is None:
            fields={"mode":"payment","payment_method_types[0]":"card","line_items[0][price_data][currency]":"eur",
                "line_items[0][price_data][product_data][name]":"RoboCare Sentinel - commande fictive "+ident,
                "line_items[0][price_data][unit_amount]":str(amount),"line_items[0][quantity]":"1",
                "success_url":ORIGIN+"/connexion","cancel_url":ORIGIN+"/connexion",
                "client_reference_id":ident,"metadata[rcs_scope]":"synthetic_sandbox"}
            result=self.transport("POST","",fields,"rcs-sandbox-v1-"+ident)
        else:
            if not isinstance(session,str) or not re.fullmatch(r"cs_test_[A-Za-z0-9]{10,200}",session): raise ValueError("invalid session")
            result=self.transport("GET","/"+session)
        if (result.get("livemode") is not False or result.get("mode") != "payment" or
            result.get("client_reference_id") != ident or type(result.get("amount_total")) is not int or
            result.get("amount_total") != amount or result.get("currency") != "eur" or
            result.get("metadata", {}).get("rcs_scope") != "synthetic_sandbox"):
            raise ValueError("unverified provider response")
        sid=result.get("id","")
        if not re.fullmatch(r"cs_test_[A-Za-z0-9]{10,200}",sid) or (session is not None and sid!=session):
            raise ValueError("invalid provider session")
        status=result.get("payment_status")
        state = result.get("status")
        if status not in {"paid","unpaid","no_payment_required"} or state not in {"open","complete","expired"}:
            raise ValueError("unexpected checkout status")
        output={"scope":"stripe_sandbox_only","session_id":sid,"payment_status":status,
                "checkout_status":state,"test_checkout_complete":session is not None and state == "complete" and status == "paid",
                "order_id":ident,"amount_cents":amount,"fulfillment":False}
        if session is None:
            url=result.get("url","")
            parts=urlsplit(url)
            if parts.scheme!="https" or parts.netloc!="checkout.stripe.com" or not parts.path.startswith("/c/pay/"):
                raise ValueError("unexpected checkout origin")
            output["checkout_url"]=url
        return output

class PremiumSandbox(Sandbox):
    """Subscription checkout verification. No live credentials or entitlements."""
    def __init__(self,key="",price="",transport=None):
        super().__init__(key,transport)
        self.price=price if isinstance(price,str) and re.fullmatch(r"price_[A-Za-z0-9]{8,100}",price) else None

    @property
    def configured(self):
        return super().configured and self.price is not None

    def info(self):
        return {"scope":"premium_test_only","checkout_configured":self.configured,
                "live_billing":False,"premium_entitlement":False}

    def subscription(self,principal,session=None):
        if not principal.active or principal.organisation!="DEMO" or "RAD" not in principal.services:
            raise PermissionError("operation denied")
        if not self.configured:
            raise RuntimeError("sandbox not configured")
        reference=hmac.new(self.key.encode("ascii"),("premium:"+principal.identity).encode("utf-8"),hashlib.sha256).hexdigest()
        if session is None:
            fields={"mode":"subscription","payment_method_types[0]":"card","line_items[0][price]":self.price,
                    "line_items[0][quantity]":"1","success_url":ORIGIN+"/connexion","cancel_url":ORIGIN+"/connexion",
                    "client_reference_id":reference,"metadata[rcs_scope]":"premium_test_only",
                    "metadata[rcs_price]":self.price}
            result=self.transport("POST","",fields,"rcs-premium-test-"+secrets.token_hex(16))
        else:
            if not isinstance(session,str) or not re.fullmatch(r"cs_test_[A-Za-z0-9]{10,200}",session):
                raise ValueError("invalid session")
            result=self.transport("GET","/"+session)
        sid=result.get("id","")
        if (result.get("livemode") is not False or result.get("mode")!="subscription" or
            result.get("client_reference_id")!=reference or result.get("metadata",{}).get("rcs_scope")!="premium_test_only" or
            result.get("metadata",{}).get("rcs_price")!=self.price or
            not re.fullmatch(r"cs_test_[A-Za-z0-9]{10,200}",sid) or (session is not None and sid!=session)):
            raise ValueError("unverified provider response")
        payment=result.get("payment_status")
        state=result.get("status")
        if payment not in {"paid","unpaid","no_payment_required"} or state not in {"open","complete","expired"}:
            raise ValueError("unexpected provider state")
        output=dict(self.info(),session_id=sid,payment_status=payment,checkout_status=state,
                    test_checkout_complete=state=="complete" and payment in {"paid","no_payment_required"})
        if session is None:
            url=result.get("url","")
            parts=urlsplit(url)
            if parts.scheme!="https" or parts.netloc!="checkout.stripe.com" or not parts.path.startswith("/c/pay/"):
                raise ValueError("unexpected checkout origin")
            output["checkout_url"]=url
        return output
