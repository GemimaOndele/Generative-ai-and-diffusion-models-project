"""Operator-enabled, bounded HTTPS self-check of the deployed synthetic preview.
Credentials never leave the exact configured first-party TLS origin.
No redirects, no mutations apart from login/logout, no response bodies logged.
"""
import json
import re
from http.cookiejar import CookieJar
from time import monotonic,sleep
from urllib.request import Request, build_opener, ProxyHandler, HTTPCookieProcessor, HTTPRedirectHandler
from urllib.error import HTTPError
from .demo_api import DEMO_USERNAMES

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def run(host,passwords,instance):
    if host!="robotcare-sentinel.onrender.com" or not re.fullmatch(r"[a-f0-9]{32}",instance):
        raise ValueError("unexpected recipe origin")
    origin="https://"+host
    def call(opener,path,method="GET",body=None,token=None):
        headers={"Origin":origin,"Accept":"application/json","User-Agent":"RCS-Deployment-Recipe/1.0"}
        if body is not None:
            headers["Content-Type"]="application/json"
        if token:
            headers["Authorization"]="Bearer "+token
        req=Request(origin+path,data=json.dumps(body).encode() if body is not None else None,headers=headers,method=method)
        try:
            with opener.open(req,timeout=30 if path=="/api/lab/multimodal" else 15) as response:
                raw=response.read(262145)
                if len(raw)>262144:
                    raise ValueError("response limit")
                return response.status,response.headers,raw
        except HTTPError as error:
            return error.code,error.headers,b""
    def opener():
        return build_opener(ProxyHandler({}),NoRedirect(),HTTPCookieProcessor(CookieJar()))
    deadline=monotonic()+120
    while monotonic()<deadline:
        try:
            status,headers,_=call(opener(),"/healthz")
            if status==200 and headers.get("X-RCS-Instance")==instance:
                break
        except OSError:
            pass
        sleep(3)
    else:
        print("RCS HTTPS role recipe: instance not reachable.",flush=True)
        return
    # No account is created, no email sent and no provider secret is logged.
    # Verify the real configured e-mail entry point and initiation of Google.
    external={"email_configured":False,"google_configured":False,"google_start":False}
    try:
        client=opener()
        status,_,raw=call(client,"/connexion/api/auth/email/status","POST",{})
        if status==200:
            config=json.loads(raw)
            external["email_configured"]=config.get("configured") is True
            external["google_configured"]="google" in config.get("social_providers",[])
        if external["email_configured"] and external["google_configured"]:
            status,headers,raw=call(client,"/connexion/api/auth/email/social-start","POST",{"provider":"google","requested_role":"operator"})
            if status==200:
                from urllib.parse import urlsplit
                url=urlsplit(json.loads(raw)["url"])
                cookie=headers.get("Set-Cookie","")
                external["google_start"]=url.scheme=="https" and bool(url.hostname) and "rcs_oauth_state=" in cookie and "HttpOnly" in cookie and "SameSite=Lax" in cookie
            else:
                external["google_start_http"]=status
    except (OSError,ValueError,TypeError,KeyError):
        external["probe_error"]=True
    print("RCS external auth initiation: "+json.dumps(external),flush=True)
    inventory_roles={"it_admin","biomedical_manager","biomedical_technician","finance","procurement"}
    checks=[]
    for role,username in DEMO_USERNAMES.items():
        client=opener()
        token=None
        started=monotonic()
        stage="login"
        try:
            stage="/connexion/api/login"
            status,_,raw=call(client,"/connexion/api/login","POST",{"username":username,"password":passwords[username]})
            if status!=200:
                raise ValueError("login")
            token=json.loads(raw)["session_token"]
            stage="/api/me"
            status,_,raw=call(client,"/api/me",token=token)
            if status!=200 or json.loads(raw)["role"]!=role:
                raise ValueError("identity")
            stage="/api/profile/account"
            status,_,raw=call(client,"/api/profile/account",token=token)
            account=json.loads(raw)
            if status!=200 or account["role"]!=role or account["username"]!=username:
                raise ValueError("own account")
            stage="/api/profile/preferences"
            status,_,raw=call(client,"/api/profile/preferences",token=token)
            prefs=json.loads(raw)
            if status!=200 or not {"alert_volume","turn_pause","ui_locale","notice_level","notice_filter"}<=set(prefs["preferences"]):
                raise ValueError("settings")
            stage="/api/profile/preferences/roundtrip"
            current_prefs=prefs["preferences"]
            status,_,raw=call(client,"/api/profile/preferences","POST",current_prefs,token=token)
            if status!=200 or json.loads(raw)["preferences"]!=current_prefs or json.loads(raw)["persistence"]!="cloud_postgresql":
                raise ValueError("settings save")
            status,_,raw=call(client,"/api/profile/preferences",token=token)
            if status!=200 or json.loads(raw)["preferences"]!=current_prefs:
                raise ValueError("settings readback")
            stage="/api/profile/photo"
            status,_,raw=call(client,"/api/profile/photo",token=token)
            if status!=200 or "photo" not in json.loads(raw):
                raise ValueError("profile photo")
            stage="/api/dashboard"
            status,_,raw=call(client,"/api/dashboard",token=token)
            if status!=200:
                raise ValueError("dashboard")
            metrics=json.loads(raw)["operational_metrics"]
            if not metrics or any(type(m["value"]) not in (int,float) for m in metrics):
                raise ValueError("dashboard metrics")
            if role in {"it_admin","biomedical_manager","biomedical_technician"}:
                stage="/api/quality/status"
                status,_,raw=call(client,"/api/quality/status",token=token)
                if status!=200:
                    raise ValueError("quality center")
                quality=json.loads(raw)
                if not any(s["source"].startswith("MIMII") and s["state"]=="verified" for s in quality["sources"]):
                    raise ValueError("audio source integrity")
                if {r["id"] for r in quality["research"]}!={"mimii","yvent","respiraworks"}:
                    raise ValueError("research evidence")
                stage="/api/lab/multimodal"
                status,_,raw=call(client,"/api/lab/multimodal",token=token)
                if status!=200 or json.loads(raw)["test_total"]!=126:
                    raise ValueError("multimodal lab")
                stage="/api/lab/fleet"
                status,_,raw=call(client,"/api/lab/fleet",token=token)
                if status!=200 or json.loads(raw)["objects"]!=504:
                    raise ValueError("fleet catalogue")
                stage="/api/quality"
                status,_,raw=call(client,"/api/quality",token=token)
                if status!=200:raise ValueError("quality test")
                stage="/api/multimodal"
                status,_,raw=call(client,"/api/multimodal",token=token)
                if status!=200:raise ValueError("medallion read")
                stage="/api/ai4i"
                status,_,raw=call(client,"/api/ai4i",token=token)
                if status!=200 or json.loads(raw)["rows"]!=10000:
                    raise ValueError("AI4I source")
            stage="/api/monitoring"
            status,_,raw=call(client,"/api/monitoring",token=token)
            if status!=(200 if role in {"it_admin","biomedical_manager"} else 403):
                raise ValueError("monitor scope")
            if status==200 and not {"recent_requests","statuses","assistant"}<=set(json.loads(raw)):
                raise ValueError("monitor data")
            stage="/api/notifications"
            status,_,raw=call(client,"/api/notifications",token=token)
            if status!=200 or json.loads(raw)["scope"]!="authorized_demo_snapshot":
                raise ValueError("notifications")
            stage="/api/profile/premium"
            status,_,raw=call(client,"/api/profile/premium",token=token)
            if status!=200 or json.loads(raw)["live_billing"] or json.loads(raw)["premium_entitlement"]:
                raise ValueError("premium boundary")
            stage="/api/assistant/study/readiness"
            status,_,raw=call(client,"/api/assistant/study/readiness",token=token)
            if status!=(200 if role=="it_admin" else 403):
                raise ValueError("reward readiness")
            stage="/api/inventory"
            status,_,_=call(client,"/api/inventory",token=token)
            if status!=(200 if role in inventory_roles else 403):
                raise ValueError("inventory")
            stage="/api/accounts"
            status,_,_=call(client,"/api/accounts",token=token)
            if status!=(200 if role=="it_admin" else 403):
                raise ValueError("directory")
            stage="/api/session"
            status,_,_=call(client,"/api/session","DELETE",token=token)
            if status!=200:
                raise ValueError("logout")
            stage="/api/me"
            status,_,_=call(client,"/api/me",token=token)
            if status!=401:
                raise ValueError("revocation")
            checks.append({"role":role,"status":"PASS","elapsed_ms":round((monotonic()-started)*1000)})
        except (OSError,ValueError,KeyError,TypeError):
            checks.append({"role":role,"status":"FAIL","stage":stage,"elapsed_ms":round((monotonic()-started)*1000)})
        finally:
            if token:
                try:
                    call(client,"/api/session","DELETE",token=token)
                except (OSError,ValueError):
                    pass
    print("RCS HTTPS role recipe: "+json.dumps({"scope":"remote_tls_synthetic_preferences_same_value_roundtrip","passed":sum(c["status"]=="PASS" for c in checks),"total":len(checks),"checks":checks}),flush=True)
