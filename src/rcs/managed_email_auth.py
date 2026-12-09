"""Bounded server-side Neon Auth email adapter. Never logs credentials or OTPs."""
import json
import re
from urllib.parse import urlsplit, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError

ORIGIN = "https://robotcare-sentinel.onrender.com"
ENDPOINTS = {
    "signup": "/sign-up/email",
    "verify": "/email-otp/verify-email",
    "resend": "/email-otp/send-verification-otp",
    "login": "/sign-in/email",
    "recover": "/email-otp/request-password-reset",
    "reset": "/email-otp/reset-password",
}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

class AuthRejected(ValueError):
    pass

class ManagedEmailAuth:
    def __init__(self, base_url=""):
        self.base = base_url.rstrip("/")
        p = urlsplit(self.base)
        self.configured = bool(p.scheme == "https" and p.hostname and
            re.fullmatch(r"[a-z0-9-]+\.neonauth\.[a-z0-9.-]+\.neon\.tech", p.hostname) and
            p.netloc == p.hostname and p.path == "/robocare/auth" and
            not p.query and not p.fragment)
        self.opener = build_opener(NoRedirect())

    def call(self, operation, data):
        return self._request("POST",ENDPOINTS[operation],data)

    def start_social(self,provider,callback):
        if provider not in {"google","microsoft"}:
            raise ValueError("provider")
        if not callback.startswith(ORIGIN+"/connexion?rcs_oauth_state="):
            raise ValueError("callback")
        result=self._request("POST","/sign-in/social",{"provider":provider,"callbackURL":callback,"disableRedirect":True})
        url=result.get("url")
        if not isinstance(url,str) or len(url)>8192:
            raise AuthRejected("provider redirect refused")
        p=urlsplit(url)
        allowed={"google":{"accounts.google.com"},"microsoft":{"login.microsoftonline.com"}}[provider]
        # The managed provider may route the first hop through its own exact origin.
        allowed.add(urlsplit(self.base).hostname)
        if p.scheme!="https" or p.hostname not in allowed or p.netloc!=p.hostname or not p.path:
            raise AuthRejected("provider redirect refused")
        return url

    def exchange_social(self,verifier):
        if not isinstance(verifier,str) or not re.fullmatch(r"[A-Za-z0-9._~+/=-]{16,2048}",verifier):
            raise ValueError("verifier")
        result=self._request("GET","/get-session?"+urlencode({"neon_auth_session_verifier":verifier}))
        user=result.get("user")
        session=result.get("session")
        if not isinstance(user,dict) or not isinstance(session,dict) or session.get("userId")!=user.get("id"):
            raise AuthRejected("provider session refused")
        return {"user":user,"token":session.get("token")}

    def _request(self,method,path,data=None):
        if not self.configured:
            raise OSError("provider unavailable")
        req = Request(self.base + path,
            data=json.dumps(data,ensure_ascii=False).encode("utf-8") if data is not None else None,
            headers={"Content-Type":"application/json","Accept":"application/json","Origin":ORIGIN},
            method=method)
        try:
            with self.opener.open(req, timeout=12) as res:
                raw = res.read(65537)
            if len(raw)>65536:
                raise OSError("provider response too large")
            parsed = json.loads(raw)
            if not isinstance(parsed, dict):
                raise OSError("provider response invalid")
            return parsed
        except HTTPError as exc:
            if 400 <= exc.code < 500:
                raise AuthRejected("provider rejected request") from None
            raise OSError("provider unavailable") from None
        except (URLError, TimeoutError, UnicodeError, json.JSONDecodeError):
            raise OSError("provider unavailable") from None

def email_value(value):
    if not isinstance(value, str):
        raise ValueError("email")
    value = value.strip().lower()
    if not 3 <= len(value) <= 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",value):
        raise ValueError("email")
    return value

def password_value(value):
    if not isinstance(value,str) or not 12 <= len(value) <= 128:
        raise ValueError("password")
    return value

def name_value(value):
    if not isinstance(value,str) or not 1 <= len(value.strip()) <= 80 or any(ord(c)<32 for c in value):
        raise ValueError("name")
    return value.strip()

def otp_value(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{6,8}",value):
        raise ValueError("otp")
    return value

def verified_subject(result, email):
    user=result.get("user")
    if not isinstance(user,dict) or user.get("emailVerified") is not True:
        raise AuthRejected("email unverified")
    subject=user.get("id")
    if not isinstance(subject,str) or not 1 <= len(subject) <= 200 or email_value(user.get("email")) != email:
        raise AuthRejected("identity mismatch")
    if not isinstance(result.get("token"),str) or not result["token"]:
        raise AuthRejected("missing provider session")
    return subject
