"""Loopback-only synthetic MVP API; no hospital data or device control.

Ephemeral demo credentials, not institutional IAM. Run as module; tokens are
written to a private temporary directory outside the repository. Never deploy
this HTTP demo server to a public network.
"""
from dataclasses import asdict
from collections import Counter, deque
from threading import Lock, RLock
import argparse
import os
import sqlite3
import time
from uuid import uuid4
import hashlib
import json
from pathlib import Path
import secrets
import re
import tempfile
import unicodedata
from wsgiref.simple_server import make_server, WSGIRequestHandler

from .access_policy import Principal, Resource, Role, allowed
from .demo_workflow import DemoWorkflow, StaleState, AssignmentUnavailable
from .discussion_media import validate_media, BODY_LIMIT as MEDIA_BODY_LIMIT
from .ticket_photo import PHOTO_BODY_LIMIT, normalize_ticket_photo
from .demo_persistence import SQLiteDemoWorkflow
from .profile_preferences import Preferences
from .preference_study import Study
from .reward_learning import readiness as reward_readiness, fit as fit_reward, candidate as reward_candidate
from .identity_state import IdentityState
from .managed_email_auth import ManagedEmailAuth, AuthRejected, email_value, password_value, name_value, otp_value, verified_subject
from .demo_telemetry import DemoTelemetry
from .dashboard_metrics import dashboard_metrics, decision_charts
from .notification_center import notifications
from .agent_briefing import briefing
from . import lia_runtime
from . import maintenance_planning as planning
from zoneinfo import ZoneInfo
PLANNING_TZ = ZoneInfo("Europe/Paris")
from .inventory_demo import Inventory, READ_ROLES as INVENTORY_READ_ROLES
from .stripe_sandbox import Sandbox, PremiumSandbox
from .data_preflight import inspect_batch
from .ingestion import SOURCE_AI4I
from . import multimodal_demo
from . import multimodal_training_lab
from .ai4i_snapshot import read_ai4i_snapshot
from .mimii_snapshot import read_mimii_samples
from .research_evidence import research_evidence
from .equipment_monitor import replay, ROLE_FOCUS, PHOTOS, visible
from .assistant_llm import configured_models, converse, prepare_conversation
from .pilot_receipts import receipt_metrics
from datetime import datetime, timedelta, timezone
# Hospital scenes for the public home hero (media/ATTRIBUTION.md): size, SHA-256, type.
HERO_MEDIA={
    "/media/HOSP-HERO.webm":(789641,"ca4db20a750feb3eaaa07078f4702ad1534456b346a44f222d31004cbc4411eb","video/webm"),
    "/media/HOSP-HERO.mp4":(907118,"db3f6dfc7b921af1adeab06f66af8fa5a78fb2a5dc192bbfc0f8fa5259d96d80","video/mp4"),
    "/media/HOSP-HERO.jpg":(63108,"2b887eb80366d2ea4c9f10b19e40d0e4c1e9c557643f5774d43a6d511124a192","image/jpeg"),
}

DEMO_PASSWORD = "RoboCareDemo2026!"
DEMO_USERNAMES = {"it_admin":"admin","biomedical_manager":"responsable","biomedical_technician":"technicien","clinical_staff":"medecin","operator":"manipulateur","midwife":"sage-femme","finance":"finance","procurement":"achats","supplier":"fournisseur"}

# Reserved, non-deliverable domain (RFC 2606 ".test"): lets the nine demo accounts sign in
# by e-mail address as well as by username, without inventing a real mailbox.
DEMO_EMAIL_DOMAIN = "demo.robocare.test"

def password_record(password):
    salt=secrets.token_bytes(16)
    return salt,hashlib.pbkdf2_hmac("sha256",password.encode("utf-8"),salt,600000)

MAX_BODY = 2048
UI = Path(__file__).with_name("ui") / "demo_roles.html"
FIXTURE = {"UDI":"1","Type":"L","Air temperature [K]":"298",
           "Process temperature [K]":"308","Rotational speed [rpm]":"1400",
           "Torque [Nm]":"40","Tool wear [min]":"10","Machine failure":"0"}

def digest(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()

def make_credentials():
    """Generate fresh demo-only credentials; no client-supplied role claims."""
    tokens, identities = {}, {}
    for role in Role:
        token = secrets.token_urlsafe(32)
        tokens[role.value] = token
        identity = "DEMO-SUPPLIER" if role == Role.SUPPLIER else "DEMO-" + role.value
        identities[digest(token)] = Principal(identity, "DEMO", frozenset({"RAD"}), role)
    return tokens, identities

def read_multimodal_snapshot(root):
    """Read-only verification against the four approved synthetic fixtures."""
    root = Path(root)
    records = []
    for kind, payload in multimodal_demo.fixtures().items():
        sha = multimodal_demo.digest(payload)
        if multimodal_demo.digest((root / "bronze" / sha).read_bytes()) != sha:
            raise ValueError("bronze integrity failure")
        expected = {"schema_version": 1, "source": "rcs-original-synthetic-v1",
                    "scope": "academic-only", "equipment": "SIM-001", "modality": kind,
                    "sha256": sha, "bytes": len(payload),
                    "features": multimodal_demo.features(kind, payload)}
        record = json.loads((root / "silver" / (sha + ".json")).read_text(encoding="utf-8"))
        if record != expected:
            raise ValueError("silver integrity failure")
        records.append(expected)
    expected = {"schema_version": 1, "scope": "synthetic-only", "equipment": "SIM-001",
                "modalities": {r["modality"]: r["features"] for r in records},
                "objects": len(records), "total_bytes": sum(r["bytes"] for r in records),
                "source_sha256": sorted(r["sha256"] for r in records),
                "clinical_status": "ND", "model_inference": False}
    if json.loads((root / "gold" / "summary.json").read_text(encoding="utf-8")) != expected:
        raise ValueError("gold integrity failure")
    return expected


OCR_VENDOR_DIR = "tesseract-7.0.0"
OCR_VENDOR = {"/vendor/" + OCR_VENDOR_DIR + "/" + name: sha for name, sha in {
    "tesseract.min.js": "000c27d9cd0def655f77b36c72a389c0ab13793aa31cb4d7aab56d09c0afbc7e",
    "worker.min.js": "576b7df7e3393e137e51849357c9adb53fe7ac1bb69bfa06cf3d61520f182c6d",
    "tesseract-core-simd-lstm.js": "e48e2f02ddae3716c8dd24bf41cd290d4efa96892d689cdc4013c2545d63f469",
    "tesseract-core-simd-lstm.wasm": "34e8d50cac216427d86bf397d610fdd9f49492539bbcdfbfccc4eda20c810bea",
    "fra.traineddata.gz": "d611139672b3752c7097e671e4a1d9209dfd37f2aeb081ef6487fba3351e9255",
    "eng.traineddata.gz": "45b4cb346724ac1774f1c36f42f182b887bcdb28ebe63e6fff90ac41f3fcff91",
}.items()}
# Lia on-device voice and vision: static controller/workers plus the pinned runtime
# (installed at build time by scripts/fetch_lia_runtime.py, never committed).
LIA_STATIC = {"/lia_local.js": ("lia_local.js", "application/javascript"),
              "/lia_worker.js": ("lia_worker.js", "application/javascript"),
              "/lia_vad_worker.js": ("lia_vad_worker.js", "application/javascript"),
              "/lia_capture_worklet.js": ("lia_capture_worklet.js", "application/javascript"),
              "/lia_models.json": ("lia_models.json", "application/json")}
# RoboCare Sentinel visual identity: original SVG marks, the design-system layer and the
# self-hosted Inter variable font (SIL OFL 1.1, @fontsource-variable/inter 5.3.2).
BRAND_STATIC = {"/rcs_brand.css": ("rcs_brand.css", "text/css; charset=utf-8"),
                "/brand/mark.svg": ("brand/mark.svg", "image/svg+xml"),
                "/brand/mark-inverse.svg": ("brand/mark-inverse.svg", "image/svg+xml"),
                "/brand/mark-mono.svg": ("brand/mark-mono.svg", "image/svg+xml"),
                "/brand/logo.svg": ("brand/logo.svg", "image/svg+xml"),
                "/brand/logo-signature.svg": ("brand/logo-signature.svg", "image/svg+xml"),
                "/brand/inter.woff2": ("brand/inter-latin-wght-normal.woff2", "font/woff2")}
BRAND_FONT_SHA256 = "7607354f1c7c3affaa83d5efbc70b35528d5f4a9d2976f5537c21a5ffc9caa90"
# Model weights come from Hugging Face at pinned revisions (src/rcs/ui/lia_models.json):
# only model files are requested there, never user audio, images or text.
LIA_MODEL_HOSTS = "https://huggingface.co https://*.hf.co"
CSP = ("default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; style-src 'self'; font-src 'self'; "
       "img-src 'self' blob:; connect-src 'self' " + LIA_MODEL_HOSTS + "; manifest-src 'self'; "
       "media-src 'self' blob: https://upload.wikimedia.org; frame-src https://www.youtube-nocookie.com; "
       "form-action 'none'; frame-ancestors 'none'")
SESSION_MAX_SECONDS = 8 * 3600  # UX-02: absolute cap, one work shift


def make_app(identities, workflow=None, telemetry=None, lake_dir=None, ai4i_csv=None, demo_password_login=False,
             private_preview_passwords=None, hosted_assistant=None, pilot_receipts_path=None, inventory=None):
    workflow = workflow if workflow is not None else DemoWorkflow()
    if inventory is None:
        if getattr(workflow, 'persistence', None) == 'cloud_postgresql':
            raise ValueError('persistent inventory repository required')
        inventory = Inventory(workflow.path.with_name('rcs_inventory_demo.sqlite') if isinstance(workflow, SQLiteDemoWorkflow) else None)
    sandbox = Sandbox(os.environ.get('RCS_STRIPE_TEST_KEY',''))
    premium = PremiumSandbox(os.environ.get('RCS_STRIPE_TEST_KEY',''),os.environ.get('RCS_STRIPE_TEST_PRICE',''))
    premium_attempts={}
    preferences = Preferences(workflow)
    preference_study = Study(workflow)
    identities = dict(identities)
    # This directory is deliberately limited to server-issued synthetic accounts.
    # No token, digest, or untrusted identity is returned by the admin endpoints.
    directory = {p.role.value: key for key, p in identities.items()
                 if p.organisation == "DEMO" and p.services == frozenset({"RAD"})
                 and p.identity == ("DEMO-SUPPLIER" if p.role == Role.SUPPLIER else "DEMO-" + p.role.value)
                 and p.active is True}
    # Separate private staging profile: no public credentials or technical tokens.
    private_preview = private_preview_passwords is not None
    if private_preview:
        if demo_password_login or set(private_preview_passwords)!=set(DEMO_USERNAMES.values()):
            raise ValueError("Nine explicit preview passwords required; no public demo mode")
        vals=list(private_preview_passwords.values())
        if any(not isinstance(p,str) or not re.fullmatch(r"[A-Za-z0-9_-]{32,100}",p) or p==DEMO_PASSWORD for p in vals) or len(set(vals))!=len(vals):
            raise ValueError("Unique high-entropy preview credentials required")
        passwords={DEMO_USERNAMES[role]:(key,*password_record(private_preview_passwords[DEMO_USERNAMES[role]])) for role,key in directory.items()}
    else:
        passwords = {DEMO_USERNAMES[role]:(key,*password_record(DEMO_PASSWORD)) for role,key in directory.items()} if demo_password_login else {}
    named_login = demo_password_login or private_preview
    failed_logins = []
    password_attempts = {}
    invited = {}
    invitations = {}
    account_requests = {}
    managed_accounts = {}
    managed_auth = ManagedEmailAuth(os.environ.get("RCS_NEON_AUTH_URL",""))
    managed_attempts = deque()
    social_pending={}
    social_providers=tuple(p for p in ("google","microsoft") if p in os.environ.get("RCS_NEON_AUTH_SOCIAL","google").split(",")) if private_preview else ()
    request_times = []
    suspended = set()
    session_started = {}

    class SessionTable(dict):
        """Live sessions. Every removal also drops the renewal start time, so
        session_started never outlives its session (logout, revocation, expiry,
        suspension, state restore)."""
        def pop(self, key, *default):
            session_started.pop(key, None)
            return super().pop(key, *default)

        def __delitem__(self, key):
            session_started.pop(key, None)
            super().__delitem__(key)

        def clear(self):
            session_started.clear()
            super().clear()

        def popitem(self):
            key, value = super().popitem()
            session_started.pop(key, None)
            return key, value
    sessions = SessionTable()
    session_ttl = 1800
    session_events = []
    identity_state = IdentityState(workflow.store) if private_preview and getattr(workflow,"persistence",None)=="cloud_postgresql" else None
    persistence_label = "cloud_postgresql" if identity_state else "memory_until_restart"
    def clock():
        return time.time() if identity_state else time.monotonic()
    base_identities=dict(identities)
    base_passwords=dict(passwords)
    # Account identity shown in the profile (first/last name, login e-mail). The name is
    # display only: sign-in always uses a unique username or e-mail, never the name.
    account_profiles={name:{"first_name":"","last_name":"","email":name+"@"+DEMO_EMAIL_DOMAIN} for name in passwords}
    def login_username(identifier):
        if "@" not in identifier:
            if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{2,39}",identifier):
                raise ValueError()
            return identifier
        email=email_value(identifier)
        return next((name for name,profile in account_profiles.items() if profile.get("email")==email),"")
    # The durable WSGI wrapper already holds this lock when a profile is saved.
    identity_lock=RLock()
    # Pending display names belong to the request, never to an unapproved username.
    pending_profile_names={}

    # UX-04: technicians are named by their login (pseudonym), never by the
    # internal identity; the client only sees an opaque handle.
    def technician_names(include_inactive=False):
        names={}
        for username,(key,*_rest) in list(passwords.items()):
            p=identities.get(key)
            if p is not None and p.role==Role.TECHNICIAN and (include_inactive or (p.active is True and key not in suspended)):
                names[p.identity]=username
        base="DEMO-"+Role.TECHNICIAN.value
        if base not in names and (include_inactive or any(p.identity==base and p.active is True and k not in suspended for k,p in identities.items())):
            names[base]=DEMO_USERNAMES[Role.TECHNICIAN.value]
        return names
    def technician_handle(identity):
        return hashlib.sha256(("rcs-technician:"+identity).encode("utf-8")).hexdigest()[:16]
    def present_tasks(principal,tasks):
        names=technician_names(include_inactive=True)
        def label(identity):
            return names.get(identity,"compte retiré")
        for task in tasks:
            who=task.pop("assignee_identity",None)
            if who is not None:
                task["assignee"]={"name":label(who),"is_me":who==principal.identity}
            for row in task.get("history",[]):
                if "assignee_identity" in row:
                    row["assignee"]=label(row.pop("assignee_identity"))
        return tasks

    def encode_identity_state():
        return {
            "version":1,
            "accounts":[{"account":account,"key":key,"role":identities[key].role.value}
                        for account,key in sorted(invited.items())],
            "passwords":{name:[identities[key].identity,salt.hex(),expected.hex()]
                         for name,(key,salt,expected) in passwords.items() if name not in base_passwords},
            "requests":{key:{"username":r["username"],"role":r["role"].value,
                             **({"managed_subject":r["managed_subject"],"email_digest":r["email_digest"]} if "managed_subject" in r else {"password_record":[v.hex() for v in r["password_record"]]})}
                        for key,r in account_requests.items()},
            "managed_accounts":{subject:dict(record) for subject,record in managed_accounts.items()},
            "invitations":{key:[role.value,expiry] for key,(role,expiry) in invitations.items()},
            "suspended":sorted(identities[key].identity for key in suspended),
            "sessions":{key:[identities[account_key].identity,expiry]
                        for key,(account_key,expiry) in sessions.items()},
            "events":session_events[-100:],
        }

    def restore_identity_state(state):
        identities.clear(); identities.update(base_identities)
        passwords.clear(); passwords.update(base_passwords)
        invited.clear(); account_requests.clear(); invitations.clear(); managed_accounts.clear()
        suspended.clear(); sessions.clear(); session_events.clear()
        if not state:
            return
        if state.get("version")!=1:
            raise ValueError("identity state version")
        for a in state["accounts"]:
            role=Role(a["role"])
            if role in {Role.ADMIN,Role.SUPPLIER} or not re.fullmatch(r"DEMO-NEW-[0-9a-f]{12}",a["account"]) or not re.fullmatch(r"[a-f0-9]{64}",a["key"]) or a["key"] in identities:
                raise ValueError("invalid stored account")
            identities[a["key"]]=Principal(a["account"],"DEMO",frozenset({"RAD"}),role)
            invited[a["account"]]=a["key"]
        by_identity={p.identity:key for key,p in identities.items()}
        for name,(account,salt,expected) in state["passwords"].items():
            if name in passwords or account not in invited:
                raise ValueError("invalid stored login")
            passwords[name]=(by_identity[account],bytes.fromhex(salt),bytes.fromhex(expected))
        for subject,r in state.get("managed_accounts",{}).items():
            if not re.fullmatch(r"[0-9a-f]{64}",subject) or r["account"] not in invited or not re.fullmatch(r"[0-9a-f]{64}",r["email_digest"]):
                raise ValueError("invalid managed identity")
            managed_accounts[subject]=dict(r)
        for key,r in state["requests"].items():
            account_requests[key]={"username":r["username"],"role":Role(r["role"])}
            if "managed_subject" in r:
                account_requests[key].update(managed_subject=r["managed_subject"],email_digest=r["email_digest"])
            else:
                account_requests[key]["password_record"]=tuple(bytes.fromhex(v) for v in r["password_record"])
        invitations.update({key:(Role(role),expiry) for key,(role,expiry) in state["invitations"].items() if expiry>clock()})
        suspended.update(by_identity[account] for account in state["suspended"] if account in by_identity and identities[by_identity[account]].role!=Role.ADMIN)
        sessions.update({key:(by_identity[account],expiry) for key,(account,expiry) in state["sessions"].items()
                         if account in by_identity and by_identity[account] not in suspended and expiry>clock()})
        session_events.extend(state["events"][-100:])

    def record_session(action, principal):
        session_events.append({"action":action,"account":principal.identity,"role":principal.role.value,"timestamp_utc":datetime.now(timezone.utc).isoformat()})
        del session_events[:-100]
    admin_resource = Resource("DEMO", "RAD", "DEMO-DIRECTORY", "identity", "active")
    assistant_calls = deque()
    assistant_lock = Lock()
    feedback_receipts = {}
    feedback_lock = Lock()

    def attach_feedback(result, owner, principal):
        telemetry.record_assistant(result)
        if result.get("llm_status") not in {"generated", "tool_result"}:
            return result
        now = time.monotonic()
        with feedback_lock:
            for key, entry in list(feedback_receipts.items()):
                if entry[0] <= now:
                    del feedback_receipts[key]
            if len(feedback_receipts) >= 500:
                return result
            receipt = uuid4().hex
            model = str(result.get("llm_model", "unknown"))[:120]
            feedback_receipts[receipt] = (now + 1800, owner, principal.role.value, model)
        return dict(result, feedback_receipt=receipt)
    telemetry = telemetry if telemetry is not None else DemoTelemetry()
    def app(env, start_response):
        started = time.perf_counter()
        request_id = str(uuid4())
        def reply(code, body, content_type="application/json; charset=utf-8", extra_headers=(), cache="no-store"):
            if (env.get("HTTP_HOST") in {"127.0.0.1:8765","localhost:8765"}
                    and env.get("REMOTE_ADDR") in {"127.0.0.1","::1"}
                    and env.get("HTTP_ORIGIN") in (None,"http://127.0.0.1:8765","http://localhost:8765")):
                event_trace = body.get("event", {}).get("trace_id") if isinstance(body, dict) else None
                telemetry.record(request_id, env.get("PATH_INFO",""), int(code.split()[0]),
                                 (time.perf_counter()-started)*1000, event_trace)
            payload = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
            start_response(code, [("Content-Type", content_type), ("Content-Length", str(len(payload))),
                ("X-Request-ID",request_id), ("Cache-Control",cache), ("X-Content-Type-Options","nosniff"),
                ("Referrer-Policy","no-referrer"), ("X-Frame-Options","DENY"),
                ("Content-Security-Policy",CSP)] + list(extra_headers))
            return [payload]
        host = env.get("HTTP_HOST","")
        if host not in {"127.0.0.1:8765","localhost:8765"}:
            return reply("403 Forbidden", {"error":"host_denied"})
        if env.get("REMOTE_ADDR") not in {"127.0.0.1","::1"}:
            return reply("403 Forbidden", {"error":"loopback_only"})
        if env.get("HTTP_ORIGIN") not in (None,"http://127.0.0.1:8765","http://localhost:8765"):
            return reply("403 Forbidden", {"error":"origin_denied"})
        path, method = env.get("PATH_INFO",""), env.get("REQUEST_METHOD","")
        if env.get("QUERY_STRING"):
            return reply("400 Bad Request", {"error":"query_not_allowed"})
        if method == "GET" and path in OCR_VENDOR:
            # Lia OCR runs in the browser only; pinned, hash-checked, cacheable by version.
            name = path.rsplit("/", 1)[1]
            try:
                payload = (UI.parent / "vendor" / OCR_VENDOR_DIR / name).read_bytes()
                if hashlib.sha256(payload).hexdigest() != OCR_VENDOR[path]:
                    raise ValueError("integrity")
            except (OSError, ValueError):
                return reply("503 Service Unavailable", {"error":"approved_asset_unavailable"})
            ctype = {"js":"application/javascript", "wasm":"application/wasm", "gz":"application/octet-stream"}[name.rsplit(".", 1)[1]]
            return reply("200 OK", payload, ctype, cache="public, max-age=604800, immutable")
        if method == "GET" and path in LIA_STATIC:
            filename, ctype = LIA_STATIC[path]
            return reply("200 OK", UI.with_name(filename).read_bytes(), ctype + "; charset=utf-8", cache="no-cache")
        if method == "GET" and path.startswith("/vendor/" + lia_runtime.DIRECTORY + "/"):
            name = path.rsplit("/", 1)[1]
            payload = lia_runtime.read_asset(name) if path == lia_runtime.served_path(name) else None
            if payload is None:
                return reply("503 Service Unavailable", {"error":"approved_asset_unavailable"})
            return reply("200 OK", payload, lia_runtime.CONTENT_TYPES[name.rsplit(".", 1)[1]],
                         cache="public, max-age=604800, immutable")
        if method=="GET" and path in {"/media/"+ident+".jpg" for ident in PHOTOS}:
            ident=path.rsplit("/",1)[1][:-4]
            try:
                payload=(UI.parent/"media"/(ident+".jpg")).read_bytes()
                if hashlib.sha256(payload).hexdigest()!=PHOTOS[ident]["sha256"]:
                    raise ValueError("integrity")
            except (OSError,ValueError):
                return reply("503 Service Unavailable",{"error":"approved_media_unavailable"})
            return reply("200 OK",payload,"image/jpeg")
        if method == "GET" and path in {"/media/CT-VID-01.webm","/media/MRI-PHANTOM-01.webm","/media/US-PHANTOM-01.webm","/media/PORTAL-BIOMED-01.webm"}|set(HERO_MEDIA):
            expected={**{k:v[:2] for k,v in HERO_MEDIA.items()},
                "/media/US-PHANTOM-01.webm":(90306,"00a0b23a7b71cfc8bdcd87b6ce5c956ca8e713be80c35c62fe39c6646ad98d34"),
                "/media/CT-VID-01.webm":(3119471,"dde6840b860a861c33eae62430dc6eb7790db1cc0b8454f8542d281d95046a14"),
                "/media/MRI-PHANTOM-01.webm":(263624,"9c20ec38e90c339477ab6b885b8eb1a6ffa1a09c1280d00b777919049d8fadba"),
                "/media/PORTAL-BIOMED-01.webm":(123842,"8e937a44502bb133c320f2657197d2ec7a91fce49c293e8805394146384e6c1b")}
            size,sha=expected[path]
            media_type=HERO_MEDIA.get(path,(0,"","video/webm"))[2]
            try:
                payload=(UI.parent/"media"/path.rsplit("/",1)[1]).read_bytes()
                if len(payload)!=size or hashlib.sha256(payload).hexdigest()!=sha:
                    raise ValueError("integrity")
            except (OSError,ValueError):
                return reply("503 Service Unavailable",{"error":"approved_media_unavailable"})
            # Single bounded byte range for browser seeking. Verify the complete file first.
            headers = [("Accept-Ranges", "bytes")]
            range_header = env.get("HTTP_RANGE")
            if range_header:
                match = re.fullmatch(r"bytes=(\d{0,12})-(\d{0,12})", range_header)
                if match and (match[1] or match[2]):
                    if match[1]:
                        lo = int(match[1]); hi = min(int(match[2]), size-1) if match[2] else size-1
                    else:
                        lo = max(0, size-int(match[2])); hi = size-1
                    if 0 <= lo <= hi < size:
                        return reply("206 Partial Content", payload[lo:hi+1], media_type,
                                     headers+[("Content-Range", f"bytes {lo}-{hi}/{size}")])
                return reply("416 Range Not Satisfiable", b"", media_type,
                             headers+[("Content-Range", f"bytes */{size}")])
            return reply("200 OK",payload,media_type,headers)
        if method == "GET" and path == "/manifest.webmanifest":
            manifest = json.loads(UI.with_name("manifest.webmanifest").read_text(encoding="utf-8"))
            # Installed cloud app opens the public home too, never forced sign-in.
            manifest["id"] = manifest["start_url"] = "/"
            if not private_preview:
                for icon in manifest["icons"]:
                    icon["src"] = icon["src"].removeprefix("/connexion")
            return reply("200 OK", json.dumps(manifest).encode(), "application/manifest+json")
        if method == "GET" and path in BRAND_STATIC:
            filename, ctype = BRAND_STATIC[path]
            payload = UI.parent.joinpath(filename).read_bytes()
            if path == "/brand/inter.woff2" and hashlib.sha256(payload).hexdigest() != BRAND_FONT_SHA256:
                return reply("503 Service Unavailable", {"error":"approved_asset_unavailable"})
            return reply("200 OK", payload, ctype, cache="no-cache")
        if method == "GET" and path in {"/icon-192.png", "/icon-512.png"}:
            return reply("200 OK", UI.with_name(path[1:]).read_bytes(), "image/png")
        if method == "GET" and path in {"/","/demo.js","/demo.css","/media_helpers.js","/equipment_ui.js","/planning_ui.js"}:
            filename, ctype = {"/":(UI,"text/html"),"/demo.js":(UI.with_name("demo_roles.js"),"application/javascript"),"/demo.css":(UI.with_name("demo_roles.css"),"text/css"),"/media_helpers.js":(UI.with_name("media_helpers.js"),"application/javascript"),"/equipment_ui.js":(UI.with_name("equipment_ui.js"),"application/javascript"),"/planning_ui.js":(UI.with_name("planning_ui.js"),"application/javascript")}[path]
            content=filename.read_bytes()
            if private_preview and path=="/":
                content=content.replace(b"MVP LOCAL",b"PLATEFORME EN LIGNE").replace(b"SERVEUR LOCAL",b"ROBOCARE SENTINEL")
                content=content.replace(b'<p class="demo-hint">Compte local de d\xc3\xa9monstration : <strong>admin</strong> \xc2\xb7 <code>RoboCareDemo2026!</code></p>',b'<p class="demo-hint">Identifiants de test prives fournis par le responsable. Pour une inscription par e-mail, utilisez une adresse a laquelle vous avez acces. Aucune donnee patient.</p>')
                content=content.replace(b'<details id="legacy-login">',b'<details id="legacy-login" hidden>')
                if b"RoboCareDemo2026!" in content:
                    return reply("503 Service Unavailable", {"error":"preview_ui_misconfigured"})
            if private_preview and path == "/" and env.get("rcs.direct_login") is True:
                for asset in (b'/demo.css', b'/demo.js', b'/media_helpers.js', b'/equipment_ui.js', b'/lia_local.js', b'/planning_ui.js',
                              b'/media/SIM-001.jpg', b'/media/SIM-002.jpg', b'/media/SIM-005.jpg',
                              b'/media/PORTAL-BIOMED-01.webm', b'/manifest.webmanifest', b'/icon-192.png',
                              b'/rcs_brand.css', b'/brand/mark.svg', b'/brand/mark-inverse.svg', b'/brand/logo.svg',
                              b'/media/SIM-003.jpg', b'/media/SIM-004.jpg', b'/media/SIM-007.jpg',
                              b'/brand/logo-signature.svg', b'/brand/mark-mono.svg',
                              b'/media/HOSP-HERO.webm', b'/media/HOSP-HERO.mp4', b'/media/HOSP-HERO.jpg'):
                    content = content.replace(b'"' + asset + b'"', b'"/connexion' + asset + b'"')
                content=content.replace(b'data-next="/media/MRI-PHANTOM-01.webm"',b'data-next="/connexion/media/PORTAL-MRI.webm"')
                content=content.replace(b'data-third="/media/CT-VID-01.webm"',b'data-third="/connexion/media/PORTAL-CT.webm"')
            return reply("200 OK",content,ctype+"; charset=utf-8")
        if method == "GET" and path == "/healthz":
            return reply("200 OK", {"status":"alive","scope":"synthetic_local_api"})
        if method == "GET" and path == "/readyz":
            try:
                workflow.event_count()
                if hasattr(inventory, "ready") and not inventory.ready():
                    raise OSError("inventory unavailable")
            except (sqlite3.Error, OSError):
                return reply("503 Service Unavailable", {"status":"not_ready"})
            return reply("200 OK", {"status":"ready","scope":"workflow_only_not_llm","persistence":getattr(workflow,"persistence","local_demo")})
        def json_body(limit=MAX_BODY):
            if env.get("CONTENT_TYPE","").split(";")[0] != "application/json":
                raise ValueError("json_required")
            n=int(env.get("CONTENT_LENGTH",""))
            if not 0 < n <= limit:
                raise ValueError("invalid_body")
            data=json.loads(env["wsgi.input"].read(n))
            if not isinstance(data,dict):
                raise ValueError("invalid_body")
            return data
        # Email identity is external; application roles still require explicit approval.
        if path.startswith("/api/auth/email/"):
            operation=path.rsplit("/",1)[1]
            if method!="POST":
                return reply("405 Method Not Allowed",{"error":"method_not_allowed"})
            if operation=="status":
                return reply("200 OK",{"configured":managed_auth.configured,"role_approval_required":True,"social_providers":list(social_providers) if managed_auth.configured else []})
            if operation not in {"signup","verify","resend","login","recover","reset","social-start","social-finish"} or not managed_auth.configured:
                return reply("503 Service Unavailable",{"error":"managed_auth_unavailable"})
            now_mono=time.monotonic()
            while managed_attempts and now_mono-managed_attempts[0]>=60:
                managed_attempts.popleft()
            if len(managed_attempts)>=20:
                return reply("429 Too Many Requests",{"error":"rate_limited"})
            managed_attempts.append(now_mono)
            try:
                data=json_body(4096)
                if operation=="social-start":
                    if not private_preview or set(data)!={"provider","requested_role"} or data["provider"] not in social_providers:
                        raise ValueError("social provider not configured")
                    role=Role(data["requested_role"])
                    if role in {Role.ADMIN,Role.SUPPLIER}:return reply("403 Forbidden",{"error":"separate_assignment_required"})
                    for key,entry in list(social_pending.items()):
                        if entry["expires"]<=now_mono:social_pending.pop(key,None)
                    if len(social_pending)>=100:return reply("429 Too Many Requests",{"error":"rate_limited"})
                    state=secrets.token_urlsafe(32)
                    callback="https://robotcare-sentinel.onrender.com/connexion?rcs_oauth_state="+state
                    url=managed_auth.start_social(data["provider"],callback)
                    social_pending[digest(state)]={"role":role,"expires":now_mono+600}
                    return reply("200 OK",{"url":url},extra_headers=[("Set-Cookie","rcs_oauth_state="+state+"; Path=/connexion; Max-Age=600; Secure; HttpOnly; SameSite=Lax")])
                if operation=="social-finish":
                    if not private_preview or set(data)!={"state","verifier"} or not isinstance(data["state"],str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",data["state"]):
                        raise ValueError("social callback")
                    trusted_state=env.get("HTTP_X_RCS_SOCIAL_STATE","")
                    if not secrets.compare_digest(data["state"],trusted_state):
                        return reply("403 Forbidden",{"error":"social_state_mismatch"})
                    entry=social_pending.pop(digest(data["state"]),None)
                    if entry is None or entry["expires"]<=now_mono:
                        return reply("401 Unauthorized",{"error":"social_state_expired"})
                    result=managed_auth.exchange_social(data["verifier"])
                    email=email_value(result.get("user",{}).get("email"))
                    role=entry["role"]
                else:
                    email=email_value(data.get("email"))
                if operation=="signup":
                    if set(data)!={"email","first_name","last_name","password"}:raise ValueError()
                    name=name_value(data["first_name"])+" "+name_value(data["last_name"])
                    managed_auth.call(operation,{"email":email,"name":name,"password":password_value(data["password"])})
                    return reply("202 Accepted",{"status":"verification_required"})
                if operation=="verify":
                    if set(data)!={"email","otp"}:raise ValueError()
                    result=managed_auth.call(operation,{"email":email,"otp":otp_value(data["otp"])})
                    if result.get("status") is not True:raise AuthRejected("verification")
                    return reply("200 OK",{"status":"verified"})
                if operation in {"resend","recover"}:
                    if set(data)!={"email"}:raise ValueError()
                    payload={"email":email}
                    if operation=="resend":payload["type"]="email-verification"
                    managed_auth.call(operation,payload)
                    return reply("202 Accepted",{"status":"request_received"})
                if operation=="reset":
                    if set(data)!={"email","otp","password"}:raise ValueError()
                    result=managed_auth.call(operation,{"email":email,"otp":otp_value(data["otp"]),"password":password_value(data["password"])})
                    if result.get("status") is not True and result.get("success") is not True:raise AuthRejected("reset")
                    owners={invited[r["account"]] for r in managed_accounts.values() if r["email_digest"]==hashlib.sha256(email.encode("utf-8")).hexdigest() and r["account"] in invited}
                    for key,(owner,_) in list(sessions.items()):
                        if owner in owners:sessions.pop(key,None)
                    return reply("200 OK",{"status":"password_reset"})
                if operation!="social-finish":
                    if set(data)!={"email","password","requested_role"}:raise ValueError()
                    result=managed_auth.call("login",{"email":email,"password":password_value(data["password"])})
                    role=Role(data["requested_role"])
                subject=hashlib.sha256(verified_subject(result,email).encode("utf-8")).hexdigest()
                linked=managed_accounts.get(subject)
                if linked is None:
                    if role in {Role.ADMIN,Role.SUPPLIER}:return reply("403 Forbidden",{"error":"separate_assignment_required"})
                    pending=next((k for k,r in account_requests.items() if r.get("managed_subject")==subject),None)
                    if pending is None:
                        if len(account_requests)>=50:return reply("503 Service Unavailable",{"error":"request_limit"})
                        pending=uuid4().hex
                        account_requests[pending]={"username":"email-"+subject[:16],"role":role,"managed_subject":subject,"email_digest":hashlib.sha256(email.encode("utf-8")).hexdigest()}
                    return reply("202 Accepted",{"status":"pending_admin_approval","request_reference":pending})
                identity_key=invited.get(linked["account"])
                principal=identities.get(identity_key)
                if principal is None or identity_key in suspended or not principal.active:
                    return reply("403 Forbidden",{"error":"operation_denied"})
                linked["email_digest"]=hashlib.sha256(email.encode("utf-8")).hexdigest()
                current=clock()
                for key,(_,expiry) in list(sessions.items()):
                    if expiry<=current:sessions.pop(key,None)
                if len(sessions)>=100:return reply("503 Service Unavailable",{"error":"session_limit"})
                value=secrets.token_urlsafe(32)
                sessions[digest(value)]=(identity_key,current+session_ttl)
                record_session("login",principal)
                return reply("200 OK",{"session_token":value,"expires_in":session_ttl,"role":principal.role.value})
            except AuthRejected:
                return reply("401 Unauthorized",{"error":"managed_auth_refused"})
            except (ValueError,TypeError,KeyError,UnicodeError):
                return reply("400 Bad Request",{"error":"invalid_request"})
            except OSError:
                return reply("503 Service Unavailable",{"error":"managed_auth_unavailable"})
        # Local invitations remain available for the test accounts.
        if path == "/api/login":
            if method != "POST":
                return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
            if not named_login:
                return reply("403 Forbidden", {"error":"password_login_disabled"})
            try:
                data=json_body()
                if set(data)!={"username","password"} or not all(isinstance(v,str) and 1<=len(v)<=254 for v in data.values()) or len(data["password"])>128:
                    raise ValueError()
                if len(data["username"])>254:
                    raise ValueError()
                username=login_username(data["username"].strip().lower())
            except (ValueError,TypeError,UnicodeError):
                return reply("400 Bad Request", {"error":"invalid_request"})
            now=time.monotonic()
            failed_logins[:]=[t for t in failed_logins if now-t<60]
            if len(failed_logins)>=10:
                return reply("429 Too Many Requests", {"error":"retry_later"})
            account=passwords.get(username)
            key,salt,expected=account if account else ("",bytes(16),bytes(32))
            actual=hashlib.pbkdf2_hmac("sha256",data["password"].encode("utf-8"),salt,600000)
            principal=identities.get(key)
            if not secrets.compare_digest(actual,expected) or principal is None or principal.active is not True or key in suspended:
                failed_logins.append(now)
                return reply("401 Unauthorized", {"error":"authentication_required"})
            now=clock()
            for session_key,pair in list(sessions.items()):
                if pair[1]<=now:
                    sessions.pop(session_key,None)
            if len(sessions)>=100:
                return reply("503 Service Unavailable", {"error":"session_limit"})
            value=secrets.token_urlsafe(32)
            sessions[digest(value)]=(key,now+session_ttl)
            record_session("login",principal)
            return reply("200 OK", {"session_token":value,"expires_in":session_ttl,"role":principal.role.value})
        if path == "/api/account-requests" and method == "POST":
            # Requests grant no identity or session. Approval is a separate admin action.
            now_request = time.monotonic()
            request_times[:] = [t for t in request_times if now_request-t < 60]
            if len(request_times) >= 10:
                return reply("429 Too Many Requests", {"error":"rate_limited"})
            request_times.append(now_request)
            try:
                data=json_body()
                if not named_login or set(data) not in ({"username","password","requested_role"},{"username","password","requested_role","first_name","last_name"}):
                    raise ValueError()
                names=(name_value(data["first_name"]),name_value(data["last_name"])) if "first_name" in data else ("","")
                username=data["username"]
                password=data["password"]
                role=Role(data["requested_role"])
                if not isinstance(username,str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{2,39}",username) or not isinstance(password,str) or not 12<=len(password)<=128 or password==DEMO_PASSWORD:
                    raise ValueError()
                if role in {Role.ADMIN,Role.SUPPLIER}:
                    return reply("403 Forbidden", {"error":"separate_assignment_required"})
            except (ValueError,TypeError,UnicodeError):
                return reply("400 Bad Request", {"error":"invalid_request"})
            # Same response for duplicate usernames; no account enumeration.
            if username.startswith("email-"):
                return reply("400 Bad Request",{"error":"reserved_username"})
            if username not in passwords and not any(r["username"]==username for r in account_requests.values()):
                if len(account_requests)>=50:
                    return reply("503 Service Unavailable", {"error":"request_limit"})
                request_id=uuid4().hex
                account_requests[request_id]={"username":username,"role":role,"password_record":password_record(password)}
                if names[0]:
                    pending_profile_names[request_id]=names
            return reply("202 Accepted", {"status":"pending_admin_approval","persistence":persistence_label})
        if path == "/api/register":
            if method != "POST":
                return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
            try:
                data=json_body()
                if set(data) not in ({"invitation"},{"invitation","username","password"}) or not isinstance(data["invitation"],str) or not 1<=len(data["invitation"])<=100:
                    raise ValueError()
                username=None
                if private_preview and set(data)!={"invitation","username","password"}:
                    raise ValueError()
                if "username" in data:
                    if not named_login or not isinstance(data["username"],str) or not isinstance(data["password"],str):
                        raise ValueError()
                    username=data["username"].strip().lower()
                    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{2,39}",username) or username.startswith("email-") or username in passwords or not 12<=len(data["password"])<=128 or (private_preview and data["password"]==DEMO_PASSWORD):
                        raise ValueError()
                key=digest(data["invitation"])
            except (ValueError,TypeError,UnicodeError):
                return reply("400 Bad Request", {"error":"invalid_request"})
            invite=invitations.get(key)
            if invite is None or invite[1]<=clock():
                invitations.pop(key,None)
                return reply("403 Forbidden", {"error":"invalid_invitation"})
            if len(invited)>=50:
                return reply("503 Service Unavailable", {"error":"account_limit"})
            invitations.pop(key)
            role=invite[0]
            account="DEMO-NEW-"+uuid4().hex[:12]
            credential=secrets.token_urlsafe(32)
            identity_key=digest(credential)
            principal=Principal(account,"DEMO",frozenset({"RAD"}),role)
            identities[identity_key]=principal
            invited[account]=identity_key
            record_session("registration",principal)
            if username is not None:
                passwords[username]=(identity_key,*password_record(data["password"]))
                account_profiles[username]={"first_name":"","last_name":"","email":None}
                return reply("201 Created", {"account":account,"role":role.value,"username":username})
            return reply("201 Created", {"account":account,"role":role.value,"bootstrap_token":credential})
        auth = env.get("HTTP_AUTHORIZATION","")
        if not auth.startswith("Bearer ") or len(auth) > 160:
            return reply("401 Unauthorized", {"error":"authentication_required"})
        try:
            auth_key = digest(auth[7:])
        except (UnicodeError, ValueError):
            return reply("401 Unauthorized", {"error":"authentication_required"})
        now = clock()
        for key, entry in list(sessions.items()):
            if entry[1] <= now:
                sessions.pop(key, None)
        entry = sessions.get(auth_key)
        if private_preview and entry is None:
            return reply("401 Unauthorized", {"error":"authentication_required"})
        identity_key = entry[0] if entry else auth_key
        principal = identities.get(identity_key)
        if principal is None or principal.active is not True or identity_key in suspended:
            return reply("401 Unauthorized", {"error":"authentication_required"})
        if path in {"/api/assistant/study/readiness","/api/assistant/study/fit"}:
            if principal.organisation!="DEMO" or "RAD" not in principal.services or principal.role!=Role.ADMIN or directory.get(principal.role.value)!=identity_key:
                return reply("403 Forbidden",{"error":"operation_denied"})
            try:
                exported=preference_study.export()
                progress=reward_readiness(exported)
                if path.endswith("/readiness") and method=="GET":
                    return reply("200 OK",dict(progress,offline_candidate=reward_candidate(exported)))
                if path.endswith("/fit") and method=="POST":
                    if json_body(512)!={"confirm_offline":True}:
                        return reply("400 Bad Request",{"error":"explicit_confirmation_required"})
                    if not progress["ready_for_offline_fit"]:
                        return reply("409 Conflict",{"error":"insufficient_recorded_votes","progress":progress})
                    return reply("200 OK",{"progress":progress,"result":fit_reward(exported)})
                return reply("405 Method Not Allowed",{"error":"method_not_allowed"})
            except (ValueError,TypeError,KeyError):
                return reply("400 Bad Request",{"error":"invalid_study"})
            except (sqlite3.Error,OSError):
                return reply("503 Service Unavailable",{"error":"study_unavailable"})
        if path in {"/api/assistant/study","/api/assistant/study/export"}:
            if principal.organisation!="DEMO" or "RAD" not in principal.services or directory.get(principal.role.value)!=identity_key:
                return reply("403 Forbidden",{"error":"operation_denied"})
            try:
                if path.endswith("/export"):
                    if principal.role!=Role.ADMIN:
                        return reply("403 Forbidden",{"error":"operation_denied"})
                    if method!="GET":
                        return reply("405 Method Not Allowed",{"error":"method_not_allowed"})
                    return reply("200 OK",preference_study.export())
                if method=="GET":
                    return reply("200 OK",preference_study.view(principal.identity))
                if method=="POST":
                    voted=preference_study.vote(principal.identity,json_body(512))
                    # Learn an offline candidate from recorded aggregates only; never modify live LLMs.
                    try:reward_candidate(preference_study.export())
                    except (ValueError,TypeError,KeyError,sqlite3.Error,OSError):pass
                    return reply("201 Created",voted)
                return reply("405 Method Not Allowed",{"error":"method_not_allowed"})
            except OverflowError:
                return reply("409 Conflict",{"error":"already_voted"})
            except (ValueError,TypeError):
                return reply("400 Bad Request",{"error":"invalid_preference"})
            except (sqlite3.Error,OSError):
                return reply("503 Service Unavailable",{"error":"study_unavailable"})
        if path=="/api/profile/identity":
            # First and last name are display data of the signed-in account only.
            if method!="POST":
                return reply("405 Method Not Allowed",{"error":"method_not_allowed"})
            username=next((name for name,(key,_,_) in passwords.items() if key==identity_key),None)
            if username is None or principal.organisation!="DEMO":
                return reply("403 Forbidden",{"error":"operation_denied"})
            try:
                data=json_body(512)
                if set(data)!={"first_name","last_name"}:
                    raise ValueError()
                first="" if data["first_name"]=="" else name_value(data["first_name"])
                last="" if data["last_name"]=="" else name_value(data["last_name"])
            except (ValueError,TypeError,UnicodeError):
                return reply("400 Bad Request",{"error":"invalid_request"})
            with identity_lock:
                account_profiles.setdefault(username,{"email":None}).update(first_name=first,last_name=last)
            return reply("200 OK",{"first_name":first,"last_name":last,"persistence":"memory_until_restart"})
        if path in {"/api/profile/account","/api/profile/sessions","/api/profile/password"}:
            if principal.organisation!="DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden",{"error":"operation_denied"})
            username=next((name for name,(key,_,_) in passwords.items() if key==identity_key),None)
            can_change=entry is not None and username is not None and username not in base_passwords and principal.identity in invited
            managed=next((subject for subject,r in managed_accounts.items() if r["account"]==principal.identity),None)
            if path=="/api/profile/account" and method=="GET":
                profile=account_profiles.get(username,{}) if managed is None else {}
                return reply("200 OK",{"username":username if managed is None else "email-"+managed[:16],"first_name":profile.get("first_name",""),"last_name":profile.get("last_name",""),"email":profile.get("email"),"role":principal.role.value,"active_sessions":sum(key==identity_key for key,_ in sessions.values()),"session_expires_in":max(0,int(entry[1]-now)) if entry else None,"password_change_available":can_change,"plan":"synthetic_demo_only"})
            if path=="/api/profile/sessions" and method=="DELETE":
                if entry is None:
                    return reply("403 Forbidden",{"error":"session_required"})
                others=[key for key,(owner,_) in sessions.items() if owner==identity_key and key!=auth_key]
                for key in others:
                    sessions.pop(key,None)
                if others:
                    record_session("revoke_other_sessions",principal)
                return reply("200 OK",{"revoked":len(others)})
            if path=="/api/profile/password" and method=="POST":
                if not can_change:
                    return reply("403 Forbidden",{"error":"password_managed_separately"})
                attempts=password_attempts.setdefault(principal.identity,[])
                attempts[:]=[t for t in attempts if now-t<60]
                if len(attempts)>=5:
                    return reply("429 Too Many Requests",{"error":"rate_limited"})
                try:
                    data=json_body(2048)
                    if set(data)!={"current_password","new_password"} or not all(isinstance(v,str) for v in data.values()) or not 1<=len(data["current_password"])<=128 or not 12<=len(data["new_password"])<=128 or data["new_password"] in (DEMO_PASSWORD,data["current_password"]):
                        raise ValueError()
                except (ValueError,TypeError):
                    return reply("400 Bad Request",{"error":"invalid_password"})
                _,salt,expected=passwords[username]
                actual=hashlib.pbkdf2_hmac("sha256",data["current_password"].encode("utf-8"),salt,600000)
                if not secrets.compare_digest(actual,expected):
                    attempts.append(now)
                    return reply("403 Forbidden",{"error":"current_password_refused"})
                passwords[username]=(identity_key,*password_record(data["new_password"]))
                password_attempts.pop(principal.identity,None)
                for key,(owner,_) in list(sessions.items()):
                    if owner==identity_key:
                        sessions.pop(key,None)
                record_session("password_changed",principal)
                return reply("200 OK",{"status":"password_changed"})
            return reply("405 Method Not Allowed",{"error":"method_not_allowed"})
        if path == "/api/profile/premium":
            if principal.organisation!="DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden",{"error":"operation_denied"})
            if method=="GET":
                return reply("200 OK",premium.info())
            if method!="POST":
                return reply("405 Method Not Allowed",{"error":"method_not_allowed"})
            try:
                data=json_body(1024)
                if set(data)=={"confirm_test"} and data["confirm_test"] is True:
                    if not premium.configured:
                        return reply("503 Service Unavailable",{"error":"sandbox_not_configured"})
                    attempts=premium_attempts.setdefault(principal.identity,[])
                    now_mono=time.monotonic()
                    attempts[:]=[v for v in attempts if now_mono-v<60]
                    if len(attempts)>=2:
                        return reply("429 Too Many Requests",{"error":"rate_limited"})
                    attempts.append(now_mono)
                    return reply("200 OK",premium.subscription(principal))
                if set(data)=={"session_id"} and isinstance(data["session_id"],str):
                    return reply("200 OK",premium.subscription(principal,data["session_id"]))
                raise ValueError("invalid subscription request")
            except PermissionError:
                return reply("403 Forbidden",{"error":"operation_denied"})
            except RuntimeError:
                return reply("503 Service Unavailable",{"error":"sandbox_not_configured"})
            except (ValueError,TypeError,KeyError,AttributeError):
                return reply("400 Bad Request",{"error":"invalid_checkout"})
            except OSError:
                return reply("503 Service Unavailable",{"error":"sandbox_unavailable"})
        if path == "/api/profile/photo":
            if principal.organisation!="DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden",{"error":"operation_denied"})
            durable = directory.get(principal.role.value)==identity_key or (identity_state is not None and principal.identity in invited)
            try:
                if method=="GET":
                    return reply("200 OK",preferences.get_photo(principal.identity,durable))
                if method=="POST":
                    data=json_body(202048)
                    if set(data)!={"photo"}:
                        raise ValueError("invalid photo")
                    return reply("200 OK",preferences.save_photo(principal.identity,durable,data["photo"]))
                return reply("405 Method Not Allowed",{"error":"method_not_allowed"})
            except (ValueError,TypeError):
                return reply("400 Bad Request",{"error":"invalid_profile_photo"})
            except (sqlite3.Error,OSError):
                return reply("503 Service Unavailable",{"error":"preferences_unavailable"})
        if path == "/api/notifications":
            if principal.organisation!="DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden",{"error":"operation_denied"})
            if method!="GET":
                return reply("405 Method Not Allowed",{"error":"read_only"})
            try:
                return reply("200 OK",notifications(principal,workflow,inventory,telemetry))
            except (sqlite3.Error,OSError):
                return reply("503 Service Unavailable",{"error":"notifications_unavailable"})
        if path == "/api/profile/preferences":
            if principal.organisation!="DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden",{"error":"operation_denied"})
            durable = directory.get(principal.role.value)==identity_key or (identity_state is not None and principal.identity in invited)
            try:
                if method=="GET":
                    return reply("200 OK",preferences.get(principal.identity,durable))
                if method=="POST":
                    return reply("200 OK",preferences.save(principal.identity,durable,json_body(1024)))
                return reply("405 Method Not Allowed",{"error":"method_not_allowed"})
            except (ValueError,TypeError):
                return reply("400 Bad Request",{"error":"invalid_preferences"})
            except (sqlite3.Error,OSError):
                return reply("503 Service Unavailable",{"error":"preferences_unavailable"})
        if path == "/api/inventory/sandbox-checkout":
            if method!="POST":
                return reply("405 Method Not Allowed",{"error":"method_not_allowed"})
            try:
                data=json_body(1024)
                if set(data) not in ({"id"},{"id","session_id"}) or ("session_id" in data and not isinstance(data["session_id"],str)):
                    raise ValueError("invalid checkout")
                return reply("200 OK",sandbox.checkout(principal,inventory,data["id"],data.get("session_id")))
            except PermissionError:
                return reply("403 Forbidden",{"error":"operation_denied"})
            except RuntimeError:
                return reply("503 Service Unavailable",{"error":"sandbox_not_configured"})
            except (ValueError,TypeError,KeyError,AttributeError):
                return reply("400 Bad Request",{"error":"invalid_checkout"})
            except (OSError,sqlite3.Error):
                return reply("503 Service Unavailable",{"error":"sandbox_unavailable"})
        if path in {"/api/inventory", "/api/inventory/requisitions", "/api/inventory/advance"}:
            try:
                if path == "/api/inventory" and method == "GET":
                    return reply("200 OK", dict(inventory.snapshot(principal),sandbox_checkout_configured=sandbox.configured))
                if method != "POST" or path == "/api/inventory":
                    return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
                data = json_body(4096)
                if path == "/api/inventory/requisitions":
                    if not isinstance(data, dict) or set(data)!={"lines"}:
                        raise ValueError("invalid cart")
                    return reply("201 Created", inventory.submit(principal, data["lines"]))
                if not isinstance(data, dict) or set(data)!={"id","action"}:
                    raise ValueError("invalid action")
                return reply("200 OK", inventory.advance(principal, data["id"], data["action"]))
            except PermissionError:
                return reply("403 Forbidden", {"error":"operation_denied"})
            except (ValueError,TypeError,UnicodeError):
                return reply("400 Bad Request", {"error":"invalid_request"})
            except OverflowError:
                return reply("409 Conflict", {"error":"request_limit"})
            except (sqlite3.Error,OSError):
                return reply("503 Service Unavailable", {"error":"inventory_unavailable"})
        if path == "/api/dashboard":
            if method!="GET":
                return reply("405 Method Not Allowed",{"error":"read_only"})
            if principal.organisation!="DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden",{"error":"operation_denied"})
            tasks=present_tasks(principal,workflow.task_view(principal))
            result={"role":principal.role.value,"focus":ROLE_FOCUS[principal.role],"tasks_visible":len(tasks),"actions_available":sum(len(t["actions"]) for t in tasks),"scope":"synthetic_demo_only"}
            result["ticket_states"] = dict(Counter(task["state"] for task in tasks))
            result["assistant_chat_configured"] = hosted_assistant is not None or configured_models() is not None
            if principal.role == Role.ADMIN:
                result["assistant_feedback_summary"] = workflow.assistant_feedback_summary()
            if hosted_assistant is not None:
                result["assistant_state"] = hosted_assistant.readiness()
            if pilot_receipts_path and principal.role in {Role.ADMIN, Role.MANAGER}:
                try:
                    result["team_alert_latency"] = receipt_metrics(pilot_receipts_path)
                except (OSError, ValueError, UnicodeError):
                    result["team_alert_latency"] = {"scope": "invalid_or_unavailable", "p95_ms": None}
            result["purchase_states"] = dict(Counter(task["state"] for task in tasks
                                                    if task["kind"] in {"replacement", "budget", "quote", "purchase"}))
            if principal.role in {Role.FINANCE, Role.PROCUREMENT, Role.SUPPLIER}:
                result["purchase_amounts"] = {}
                for task in tasks:
                    if "quote_cents" in task:
                        state = task["state"]
                        result["purchase_amounts"][state] = result["purchase_amounts"].get(state, 0) + task["quote_cents"]
            if visible(principal):
                result["equipment_count"] = len(visible(principal))
            if principal.role==Role.ADMIN:
                result["transversal"]={"workflow_events":workflow.event_count(),"roles":[{"role":r.value,"focus":ROLE_FOCUS[r],"tasks":workflow.task_view(Principal("DEMO-SUPPLIER" if r==Role.SUPPLIER else "DEMO-"+r.value,"DEMO",frozenset({"RAD"}),r))} for r in Role],"business_approval":False}
                distinct = {task["resource_id"]: task["state"]
                            for entry in result["transversal"]["roles"] for task in entry["tasks"]}
                result["transversal"]["ticket_states"] = dict(Counter(distinct.values()))
                purchases = {task["resource_id"]: task["state"]
                             for entry in result["transversal"]["roles"] for task in entry["tasks"]
                             if task["kind"] in {"replacement", "budget", "quote", "purchase"}}
                result["purchase_states"] = dict(Counter(purchases.values()))
                for entry in result["transversal"]["roles"]:
                    for task in entry["tasks"]:
                        task.pop("quote_cents", None)
                        task.pop("history", None)
                        task.pop("assignee_identity", None)
            # Aggregate the same authorized task projection as this dashboard.
            profile = {}
            rows = (task for entry in result["transversal"]["roles"] for task in entry["tasks"]) if principal.role == Role.ADMIN else iter(tasks)
            for task in rows:
                row = profile.setdefault(task["resource_id"], {"kind": task["kind"], "actionable": False})
                row["actionable"] = row["actionable"] or bool(task["actions"])
            result["task_profile"] = {
                "scope": "distinct_transversal" if principal.role == Role.ADMIN else "account_visible",
                "total": len(profile),
                "kinds": dict(Counter(row["kind"] for row in profile.values())),
                "actionable": sum(row["actionable"] for row in profile.values()),
            }
            result["operational_metrics"] = dashboard_metrics(principal,tasks,inventory,telemetry)
            open_work=[t for t in tasks if t["kind"] in {"incident","intervention"} and t["state"]!="closed"]
            if principal.role==Role.TECHNICIAN:
                result["operational_metrics"].append(dict(key="assigned_to_me",label="Interventions qui me sont assignées",value=sum(1 for t in open_work if t.get("assignee",{}).get("is_me")),unit="count",source="workflow_demo",note="Dossiers ouverts assignés nominativement à votre compte."))
            if principal.role==Role.MANAGER:
                result["operational_metrics"].append(dict(key="unassigned_open",label="Dossiers sans technicien assigné",value=sum(1 for t in open_work if "assign" in t["actions"] and "assignee" not in t),unit="count",source="workflow_demo",note="Incidents et interventions ouverts à assigner."))
                result["operational_metrics"].append(dict(key="awaiting_closure",label="Interventions à valider pour clôture",value=sum(1 for t in tasks if "close" in t["actions"]),unit="count",source="workflow_demo",note="Travaux consignés par un technicien, en attente de votre validation."))
            result["decision_charts"] = decision_charts(principal,tasks,result["operational_metrics"],inventory,telemetry)
            # Server-side freshness: the UI shows when these figures were computed,
            # not when the browser happened to render them.
            result["generated_at_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            return reply("200 OK",result)
        if path.startswith("/api/equipment/replay/"):
            if method!="GET":
                return reply("405 Method Not Allowed",{"error":"read_only"})
            if principal.organisation!="DEMO" or "RAD" not in principal.services or principal.role in {Role.FINANCE,Role.PROCUREMENT,Role.SUPPLIER}:
                return reply("403 Forbidden",{"error":"operation_denied"})
            step=path.rsplit("/",1)[1]
            if step not in tuple(str(i) for i in range(8)):
                return reply("400 Bad Request",{"error":"invalid_step"})
            return reply("200 OK",replay(principal,int(step)))
        if method == "GET" and re.fullmatch(r"/api/assistant/jobs/[0-9a-f]{32}", path):
            result = hosted_assistant.poll(auth_key, path.rsplit("/", 1)[1]) if hosted_assistant else None
            if result is None:
                return reply("404 Not Found", {"error": "job_not_found"})
            return reply("200 OK", attach_feedback(result, auth_key, principal))
        if path.startswith("/api/equipment/vigilance/"):
            if method != "GET":
                return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
            ident = path.rsplit("/", 1)[-1]
            if ident not in {row[0] for row in visible(principal)}:
                return reply("403 Forbidden", {"error":"operation_denied"})
            from .public_vigilance import vigilance
            return reply("200 OK", vigilance(ident))
        if path == "/api/assistant/public-research":
            if principal.organisation!="DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden",{"error":"operation_denied"})
            if method!="POST":
                return reply("405 Method Not Allowed",{"error":"method_not_allowed"})
            try:
                data=json_body(1024)
                if set(data)!={"query","confirm_public"} or data["confirm_public"] is not True:
                    raise ValueError()
                from .public_research import search
                return reply("200 OK",search(data["query"]))
            except (TypeError,ValueError,UnicodeError):
                return reply("400 Bad Request",{"error":"public_keywords_required"})
            except OSError:
                return reply("503 Service Unavailable",{"error":"public_source_unavailable"})
        if path == "/api/assistant/search":
            if principal.organisation != "DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden", {"error":"operation_denied"})
            if method != "POST":
                return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
            try:
                data = json_body(2048)
                query = data.get("query")
                if set(data) != {"query"} or not isinstance(query, str) or not 1 <= len(query.strip()) <= 120 or len(query)>120:
                    raise ValueError()
                def normalized(value):
                    return "".join(c for c in unicodedata.normalize("NFKD", value.casefold()) if not unicodedata.combining(c))
                words = normalized(query.strip()).split()
                def matches(*values):
                    haystack = normalized(" ".join(values))
                    return all(word in haystack for word in words)
                names = {"incoming":"signalement", "incident":"incident", "intervention":"intervention",
                         "replacement":"remplacement achat", "budget":"budget", "quote":"devis", "purchase":"commande achat"}
                found = [{"kind":"dossier","id":t["resource_id"],"label":names.get(t["kind"],t["kind"]),
                          "state":t["state"],"destination":"open_cases"}
                         for t in workflow.task_view(principal)
                         if matches(t["resource_id"], t["kind"], names.get(t["kind"],""), t["state"])]
                found += [{"kind":"equipment","id":ident,"label":family,"state":service,"destination":"open_fleet"}
                          for ident,family,service,_ in visible(principal) if matches(ident,family,service)]
            except (TypeError, ValueError, UnicodeError):
                return reply("400 Bad Request", {"error":"invalid_request"})
            except (sqlite3.Error, OSError):
                return reply("503 Service Unavailable", {"error":"workflow_unavailable"})
            return reply("200 OK", {"scope":"authorized_synthetic_workspace","results":found[:20],"truncated":len(found)>20})
        if path == "/api/assistant/feedback":
            if principal.organisation != "DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden", {"error":"operation_denied"})
            if method != "POST":
                return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
            try:
                data = json_body(2048)
                receipt, rating = data.get("receipt"), data.get("rating")
                if set(data) != {"receipt","rating"} or not isinstance(receipt,str) or not re.fullmatch(r"[0-9a-f]{32}",receipt) or rating not in ("helpful","unhelpful"):
                    raise ValueError()
                with feedback_lock:
                    entry = feedback_receipts.get(receipt)
                    if not entry or entry[0] <= time.monotonic() or entry[1] != auth_key:
                        return reply("404 Not Found", {"error":"feedback_receipt_unavailable"})
                    workflow.record_assistant_feedback(receipt, entry[2], entry[3], rating,
                                                       datetime.now(timezone.utc).isoformat())
                    del feedback_receipts[receipt]
            except (TypeError, ValueError, UnicodeError):
                return reply("400 Bad Request", {"error":"invalid_request"})
            except OverflowError:
                return reply("409 Conflict", {"error":"feedback_limit"})
            except (sqlite3.Error,OSError):
                return reply("503 Service Unavailable", {"error":"feedback_storage_unavailable"})
            return reply("201 Created", {"recorded":True,"training_approved":False})
        if path == "/api/assistant/chat":
            if principal.organisation != "DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden", {"error":"operation_denied"})
            if method != "POST":
                return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
            try:
                data = json_body(180000)
                required = {"equipment_id", "step", "question", "previous"}
                if not required <= set(data) or set(data) - required - {"language", "voice"} or type(data.get("voice",False)) is not bool:
                    raise ValueError("invalid request")
                if data["equipment_id"] is not None and not visible(principal):
                    raise PermissionError("operation denied")
                if configured_models():
                    now = time.monotonic()
                    with assistant_lock:
                        while assistant_calls and assistant_calls[0] <= now - 60:
                            assistant_calls.popleft()
                        if len(assistant_calls) >= 10:
                            return reply("429 Too Many Requests", {"error":"rate_limited"})
                        assistant_calls.append(now)
                args = (principal, data["equipment_id"], data["step"], data["question"],
                        data["previous"], data.get("language", "fr"))
                # Explicit, read-only tools use server-owned data, never invented model numbers.
                question = data["question"]
                if isinstance(question, str):
                    intent = "".join(c for c in unicodedata.normalize("NFKD", question.casefold()) if not unicodedata.combining(c))
                    intent = " ".join(intent.rstrip(" ?.!").split())
                    # The assistant's identity is a server-owned fact, not a model guess.
                    # Restrict the shortcut to whole identity questions, never mixed requests.
                    identity_intent = intent.replace("’", "'")
                    identity_intent = re.sub(r"^(?:bonjour|bonsoir|salut|hello|hi)[, !.]+", "", identity_intent)
                    identity_intent = identity_intent.rstrip(" ?.!").strip()
                    if identity_intent in {"comment t'appelles-tu", "comment tu t'appelles",
                                           "comment vous appelez-vous", "quel est ton nom",
                                           "quel est votre nom", "qui es-tu", "qui etes-vous",
                                           "what is your name", "what's your name", "who are you"}:
                        _, safe = prepare_conversation(*args)
                        english = data.get("language", "fr") == "en"
                        text = ("Hello, I am RoboCare AI, the RoboCare Sentinel workspace assistant. How can I help?"
                                if english else "Bonjour, je suis RoboCare AI, l’assistant de RoboCare Sentinel. Comment puis-je vous aider ?")
                        result = dict(safe, llm_status="tool_result", llm_model="RoboCare tools",
                                      text=text, answer_complete=True, scope="assistant_identity",
                                      mutation_executed=False)
                        return reply("200 OK", attach_feedback(result, auth_key, principal))
                    # Natural-language status requests use the authorized replay, not CPU generation.
                    status_query = (re.search(r"\b(?:etat|statut|status|condition)\b", intent)
                                    and re.search(r"\b(?:machine|machines|equipement|equipements|equipment|device|devices|sim-\d{3})\b", intent)
                                    and not re.search(r"\b(?:reparer|regler|arreter|debrancher|patient|predire|prevision|panne|repair|adjust|disconnect|predict|failure)\b", intent))
                    if status_query:
                        _, safe = prepare_conversation(*args)
                        english = data.get("language","fr") == "en"
                        explicit = set(re.findall(r"\bsim-\d{3}\b", intent))
                        selected = data["equipment_id"]
                        # Never substitute a different machine or disclose an unauthorized identifier.
                        if len(explicit) == 1:
                            selected = next(iter(explicit)).upper()
                        snapshot = replay(principal, data["step"] if selected == data["equipment_id"] and selected is not None else 0)
                        devices = snapshot["devices"]
                        target = next((d for d in devices if d["id"] == selected), None) if len(explicit) <= 1 else None
                        colors = {"green":("vert","green"),"orange":("orange","orange"),"red":("rouge","red"),"gray":("gris (donnée absente)","gray (missing data)")}
                        if target:
                            color = colors[target["status"]][int(english)]
                            value = target["value"]
                            message = (f"{target['id']} — {target['family']}: simulated status {color}, replay point {snapshot['step']+1}/8. "
                                       f"Demo index: {value if value is not None else 'not measured'}. No real sensor or clinical diagnosis." if english else
                                       f"{target['id']} — {target['family']} : état simulé {color}, point de rejeu {snapshot['step']+1}/8. "
                                       f"Indice de démonstration : {value if value is not None else 'non mesuré'}. Aucun capteur réel ni diagnostic clinique.")
                        else:
                            ids = ", ".join(d["id"] for d in devices[:12])
                            message = (("Which machine? Select one in the monitoring view or specify an authorized identifier: "+ids+".") if english else
                                       ("De quelle machine s’agit-il ? Sélectionnez-la dans le monitoring ou indiquez un identifiant autorisé : "+ids+".")) if devices else (
                                       "No equipment is visible to this account." if english else "Aucun équipement n’est visible pour ce compte.")
                            if selected is not None or explicit:
                                message = ("The requested machine is not available in your scope. " if english else "La machine demandée n’est pas disponible dans votre périmètre. ")+message
                        result = dict(safe,llm_status="tool_result",llm_model="RoboCare tools",text=message,answer_complete=True,scope="synthetic_replay_only")
                        if devices:
                            result["workspace_action"]="open_fleet"
                        return reply("200 OK",attach_feedback(result,auth_key,principal))
                    machine_count = re.fullmatch(r"combien (?:de |d')?(?:machines|equipements)(?: (?:sont visibles|ai-je|dans mon parc|dans mon espace|sont accessibles))?", intent)
                    task_count = re.fullmatch(r"combien de (?:dossiers|tickets)(?: (?:sont visibles|ai-je|dans mon espace|sont accessibles))?", intent)
                    summary = intent in {"mes indicateurs", "resume mes indicateurs", "affiche mes indicateurs", "bilan de mon espace", "mon tableau de bord"}
                    stock_query = intent in {"etat du stock", "resume le stock", "resume du stock", "quelles pieces manquent", "quels articles manquent", "besoins de reapprovisionnement", "stock bas"}
                    if intent in {"plan de travail","prepare mon plan de travail","quelles sont mes priorites du jour","priorites du jour","bilan des priorites","que dois-je traiter","work plan","daily priorities","what should i review"}:
                        _, safe = prepare_conversation(*args)
                        result=dict(safe)
                        result.update(briefing(principal,workflow,inventory,telemetry,data.get("language","fr")))
                        result.update(llm_status="tool_result",llm_model="RoboCare tools")
                        return reply("200 OK",attach_feedback(result,auth_key,principal))
                    if stock_query:
                        _, safe = prepare_conversation(*args)
                        data_stock = inventory.snapshot(principal)
                        low = [x for x in data_stock["items"] if x["quantity"] is not None and x["quantity"] <= x["minimum"]]
                        if data.get("language","fr") == "en":
                            message = f"{len(low)} demo items at or below their reorder threshold. No real supplier or payment."
                        else:
                            message = f"{len(low)} référence(s) au seuil ou en dessous. "
                            message += "; ".join(f"{x['sku']}: {x['quantity']} en stock, besoin estimé {x['reorder_quantity']}" for x in low)
                            message += ". Stock fictif, aucun achat exécuté."
                        result = dict(safe, llm_status="tool_result", llm_model="Outils métier RoboCare", text=message, workspace_action="open_inventory")
                        return reply("200 OK", attach_feedback(result, auth_key, principal))
                    if machine_count or task_count or summary:
                        _, safe = prepare_conversation(*args)
                        tasks = workflow.task_view(principal)
                        equipment = len(visible(principal))
                        actionable = sum(bool(t["actions"]) for t in tasks)
                        if principal.role == Role.ADMIN:
                            distinct = {}
                            for role in Role:
                                account = Principal("DEMO-SUPPLIER" if role == Role.SUPPLIER else "DEMO-"+role.value,"DEMO",frozenset({"RAD"}),role)
                                for t in workflow.task_view(account):
                                    distinct[t["resource_id"]] = distinct.get(t["resource_id"],False) or bool(t["actions"])
                            task_total, actionable = len(distinct), sum(distinct.values())
                        else:
                            task_total = len(tasks)
                        if data.get("language","fr") == "en":
                            message = (f"{equipment} visible equipment items." if machine_count else
                                       f"{task_total} visible cases." if task_count else
                                       f"{task_total} cases, {actionable} with an authorized action, {equipment} visible equipment items.")
                            message += " Authorized demonstration data; not live hospital telemetry."
                        else:
                            message = (f"{equipment} équipement(s) visible(s)." if machine_count else
                                       f"{task_total} dossier(s) visible(s)." if task_count else
                                       f"{task_total} dossier(s), dont {actionable} avec action autorisée ; {equipment} équipement(s) visible(s).")
                            message += " Données de démonstration du périmètre autorisé, pas de télémétrie hospitalière réelle."
                        result = dict(safe, llm_status="tool_result", llm_model="Outils métier RoboCare", text=message,
                                      workspace_action="open_fleet" if machine_count and equipment else "open_cases" if task_count else "open_dashboard")
                        return reply("200 OK", attach_feedback(result, auth_key, principal))
                # Curated equipment questions use the same validated server replay as
                # the dashboard. No LLM queue, no generated maintenance instructions.
                from .maintenance_assistant import QUESTIONS, answer
                if data["equipment_id"] is not None and data.get("language","fr") == "fr" and isinstance(question,str) and question.strip() in QUESTIONS:
                    _, safe = prepare_conversation(*args)
                    observed = answer(principal, data["equipment_id"], data["step"], question.strip(), equipment_reader=True)
                    result = {**safe, **observed, "llm_status":"tool_result", "llm_model":"Calcul serveur RoboCare"}
                    return reply("200 OK", attach_feedback(result, auth_key, principal))
                from .assistant_documents import retrieve
                document = retrieve(data["question"], data.get("language","fr"))
                if document is not None:
                    _, safe = prepare_conversation(*args)
                    result = dict(safe, **document) if not set(safe).intersection(document) else {**safe, **document}
                    result.update(llm_status="tool_result", llm_model="Documentation RoboCare")
                    return reply("200 OK", attach_feedback(result, auth_key, principal))
                if hosted_assistant is not None:
                    tasks = workflow.task_view(principal)
                    kinds = Counter(t["kind"] for t in tasks)
                    task_counts = ", ".join(f"{kind}: {count}" for kind, count in sorted(kinds.items()))
                    context = (f"Dossiers de démonstration visibles: {len(tasks)}; "
                               f"avec action autorisée: {sum(bool(t['actions']) for t in tasks)}; "
                               f"catégories: {task_counts or 'aucune'}; "
                               f"équipements visibles: {len(visible(principal))}. "
                               "Ces chiffres concernent uniquement le périmètre du compte.")
                    conversation, fallback = prepare_conversation(*args, workspace_facts=context)
                    if data.get("voice",False):
                        conversation[0]["content"] += " Pour un échange vocal, réponds en 1 à 3 phrases courtes et complètes. In English, answer in 1 to 3 complete short sentences."
                        fallback["voice_turn"] = True
                    result = hosted_assistant.submit(auth_key, conversation, fallback)
                else:
                    result = converse(*args)
            except PermissionError:
                return reply("403 Forbidden", {"error":"operation_denied"})
            except (TypeError, ValueError, UnicodeError):
                return reply("400 Bad Request", {"error":"invalid_request"})
            return reply("200 OK", attach_feedback(result, auth_key, principal))
        if path == "/api/assistant":
            from .maintenance_assistant import answer
            if method != "POST":
                return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
            try:
                data = json_body()
                if set(data) != {"equipment_id", "step", "question"}:
                    raise ValueError("invalid request")
                result = answer(principal, data["equipment_id"], data["step"], data["question"])
                from .assistant_llm import explain
                result = explain(result, data["question"])
            except PermissionError:
                return reply("403 Forbidden", {"error":"operation_denied"})
            except (ValueError, TypeError, UnicodeError):
                return reply("400 Bad Request", {"error":"invalid_request"})
            return reply("200 OK", result)
        if path == "/api/account-requests":
            if not allowed(principal,"manage",admin_resource):
                return reply("403 Forbidden", {"error":"operation_denied"})
            if method == "GET":
                return reply("200 OK", {"requests":[{"id":key,"username":r["username"],"requested_role":r["role"].value} for key,r in account_requests.items()],"persistence":persistence_label})
            return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
        if path == "/api/account-decisions":
            if not allowed(principal,"manage",admin_resource):
                return reply("403 Forbidden", {"error":"operation_denied"})
            if method != "POST":
                return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
            try:
                data=json_body()
                if set(data)!={"request_id","approve"} or not isinstance(data["request_id"],str) or type(data["approve"]) is not bool:
                    raise ValueError()
            except (ValueError,TypeError,UnicodeError):
                return reply("400 Bad Request", {"error":"invalid_request"})
            pending=account_requests.get(data["request_id"])
            if pending is None:
                return reply("404 Not Found", {"error":"request_not_found"})
            if data["approve"]:
                if len(invited)>=50 or pending["username"] in passwords or pending.get("managed_subject") in managed_accounts:
                    return reply("409 Conflict", {"error":"account_unavailable"})
                account="DEMO-NEW-"+uuid4().hex[:12]
                identity_key=digest(secrets.token_urlsafe(32))
                approved=Principal(account,"DEMO",frozenset({"RAD"}),pending["role"])
                identities[identity_key]=approved
                invited[account]=identity_key
                if "managed_subject" in pending:
                    managed_accounts[pending["managed_subject"]]={"account":account,"email_digest":pending["email_digest"]}
                else:
                    passwords[pending["username"]]=(identity_key,*pending["password_record"])
                    first,last=pending_profile_names.get(data["request_id"],("",""))
                    account_profiles[pending["username"]]={"first_name":first,"last_name":last,"email":None}
            pending_profile_names.pop(data["request_id"],None)
            account_requests.pop(data["request_id"])
            record_session("approve_account" if data["approve"] else "reject_account",principal)
            return reply("200 OK", {"status":"approved" if data["approve"] else "rejected"})
        if path == "/api/invitations":
            if not allowed(principal,"manage",admin_resource):
                return reply("403 Forbidden", {"error":"operation_denied"})
            if method != "POST":
                return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
            try:
                data=json_body()
                if set(data)!={"role"} or not isinstance(data["role"],str):
                    raise ValueError()
                role=Role(data["role"])
            except (ValueError,TypeError,UnicodeError):
                return reply("400 Bad Request", {"error":"invalid_request"})
            # Supplier and admin accounts require separate assignment processes.
            if role in {Role.ADMIN,Role.SUPPLIER}:
                return reply("403 Forbidden", {"error":"role_not_invitable"})
            for key, invite in list(invitations.items()):
                if invite[1]<=now:
                    invitations.pop(key,None)
            if len(invitations)>=50:
                return reply("503 Service Unavailable", {"error":"invitation_limit"})
            invitation=secrets.token_urlsafe(32)
            invitations[digest(invitation)]=(role,now+600)
            return reply("201 Created", {"invitation":invitation,"role":role.value,"expires_in":600})
        if path == "/api/registered-accounts":
            if not allowed(principal,"manage",admin_resource):
                return reply("403 Forbidden", {"error":"operation_denied"})
            if method=="GET":
                return reply("200 OK", {"accounts":[{"account":account,"role":identities[key].role.value,"active":key not in suspended} for account,key in sorted(invited.items())]})
            if method!="POST":
                return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
            try:
                data=json_body()
                if set(data)!={"account","active"} or not isinstance(data["account"],str) or type(data["active"]) is not bool:
                    raise ValueError()
            except (ValueError,TypeError,UnicodeError):
                return reply("400 Bad Request", {"error":"invalid_request"})
            key=invited.get(data["account"])
            if key is None:
                return reply("403 Forbidden", {"error":"operation_denied"})
            if data["active"]:
                suspended.discard(key)
            else:
                suspended.add(key)
                for session_key,pair in list(sessions.items()):
                    if pair[0]==key:
                        sessions.pop(session_key,None)
            record_session("reactivate" if data["active"] else "suspend",identities[key])
            return reply("200 OK", {"account":data["account"],"active":data["active"]})
        if path == "/api/session/renew":
            # UX-02: sliding renewal of a live named session, capped by an
            # absolute lifetime so a session cannot be kept open indefinitely.
            if method != "POST":
                return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
            if entry is None:
                return reply("403 Forbidden", {"error":"session_required"})
            started=session_started.setdefault(auth_key, entry[1]-session_ttl)
            expiry=min(now+session_ttl, started+SESSION_MAX_SECONDS)
            if expiry-now<60:
                return reply("409 Conflict", {"error":"session_max_lifetime"})
            sessions[auth_key]=(identity_key, expiry)
            record_session("renew", principal)
            return reply("200 OK", {"expires_in":int(expiry-now),"max_lifetime_s":SESSION_MAX_SECONDS})
        if path == "/api/session":
            if method == "POST":
                if entry is not None:
                    return reply("403 Forbidden", {"error":"bootstrap_required"})
                if len(sessions) >= 100:
                    return reply("503 Service Unavailable", {"error":"session_limit"})
                value = secrets.token_urlsafe(32)
                sessions[digest(value)] = (identity_key, now + session_ttl)
                record_session("login", principal)
                return reply("200 OK", {"session_token":value,"expires_in":session_ttl,"role":principal.role.value})
            if method == "DELETE":
                if entry is None:
                    return reply("403 Forbidden", {"error":"session_required"})
                sessions.pop(auth_key, None)
                record_session("logout", principal)
                return reply("200 OK", {"status":"revoked"})
            return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
        if path == "/api/sessions":
            if not allowed(principal, "manage", admin_resource):
                return reply("403 Forbidden", {"error":"operation_denied"})
            if method != "GET":
                return reply("405 Method Not Allowed", {"error":"read_only"})
            return reply("200 OK", {"active_sessions":len(sessions),"by_role":{r.value:sum(1 for k,t in sessions.values() if identities[k].role==r) for r in Role},"events":list(session_events)})
        if method == "GET" and path == "/api/me":
            return reply("200 OK", {"role":principal.role.value,"scope":"synthetic_demo_only"})
        if path == "/api/accounts":
            if not allowed(principal, "manage", admin_resource):
                return reply("403 Forbidden", {"error":"operation_denied"})
            if method == "GET":
                return reply("200 OK", {"scope":"synthetic_session_directory", "accounts":[
                    {"role":role, "active":key not in suspended, "protected":role==Role.ADMIN.value}
                    for role,key in sorted(directory.items())]})
            if method != "POST":
                return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
            if env.get("CONTENT_TYPE","").split(";")[0] != "application/json":
                return reply("415 Unsupported Media Type", {"error":"json_required"})
            try:
                n=int(env.get("CONTENT_LENGTH",""))
                if not 0 < n <= MAX_BODY:
                    raise ValueError()
                data=json.loads(env["wsgi.input"].read(n))
                if not isinstance(data,dict) or set(data)!={"role","active"} or not isinstance(data["role"],str) or type(data["active"]) is not bool:
                    raise ValueError()
            except (ValueError,TypeError,UnicodeError):
                return reply("400 Bad Request", {"error":"invalid_request"})
            role=data["role"]
            if role==Role.ADMIN.value or role not in directory:
                return reply("403 Forbidden", {"error":"operation_denied"})
            key=directory[role]
            if data["active"]:
                suspended.discard(key)
            else:
                suspended.add(key)
                for session_key, pair in list(sessions.items()):
                    if pair[0] == key:
                        sessions.pop(session_key, None)
                record_session("suspend", identities[key])
            return reply("200 OK", {"role":role,"active":data["active"],"scope":"synthetic_session_directory"})
        if re.fullmatch(r"/api/dossiers/(?:TICKET-[0-9a-f]{32}|DEMO-INCIDENT|DEMO-REPLACEMENT)/messages/[0-9a-f]{32}/media",path):
            if method!="GET":
                return reply("405 Method Not Allowed",{"error":"read_only"})
            try:
                return reply("200 OK",workflow.discussion_media(principal,path.split("/")[3],path.split("/")[5]))
            except PermissionError:
                return reply("403 Forbidden",{"error":"operation_denied"})
            except (ValueError,TypeError,KeyError,sqlite3.Error,OSError):
                return reply("503 Service Unavailable",{"error":"media_unavailable"})
        if re.fullmatch(r"/api/dossiers/(?:TICKET-[0-9a-f]{32}|DEMO-INCIDENT|DEMO-REPLACEMENT)/messages", path):
            if method not in {"GET", "POST"}:
                return reply("405 Method Not Allowed", {"error": "method_not_allowed"})
            try:
                text = None
                attachment=None
                if method == "POST":
                    payload = json_body(MEDIA_BODY_LIMIT)
                    if set(payload) not in ({"text"},{"text","media"}) or not isinstance(payload["text"], str):
                        raise ValueError("invalid message")
                    text=payload["text"]
                    if "media" in payload:
                        attachment=validate_media(payload["media"])
                        if not text.strip():
                            text={"audio":"[Audio]","video":"[Vidéo]","image":"[Image]"}[attachment[0].split("/")[0]]
                result = workflow.discussion(principal, path.split("/")[3], text, attachment)
            except PermissionError:
                return reply("403 Forbidden", {"error": "operation_denied"})
            except (ValueError, TypeError, UnicodeError):
                return reply("400 Bad Request", {"error": "invalid_message"})
            except OverflowError:
                return reply("409 Conflict", {"error": "message_limit"})
            except (sqlite3.Error, OSError):
                return reply("503 Service Unavailable", {"error": "workflow_unavailable"})
            return reply("201 Created" if method == "POST" else "200 OK", result)
        if method == "POST" and path == "/api/tickets":
            try:
                data = json_body(PHOTO_BODY_LIMIT)
                if set(data) - {"photo_png", "description", "log_excerpt"}:
                    raise ValueError()
                observation = {}
                for key, limit in (("description", 600), ("log_excerpt", 2500)):
                    if key not in data:
                        continue
                    value = data[key]
                    if (not isinstance(value, str) or len(value) > limit or
                            any(ord(character) < 32 and character not in "\n\r\t" for character in value)):
                        raise ValueError()
                    if value.strip():
                        observation[key] = value.strip()
                photo = normalize_ticket_photo(data["photo_png"]) if "photo_png" in data else None
                event = workflow.create_ticket(principal, photo, observation)
            except (ValueError, TypeError, UnicodeError):
                return reply("400 Bad Request", {"error":"invalid_request"})
            except PermissionError:
                return reply("403 Forbidden", {"error":"operation_denied"})
            except OverflowError:
                return reply("409 Conflict", {"error":"ticket_limit"})
            except (sqlite3.Error, OSError):
                return reply("503 Service Unavailable", {"error":"workflow_unavailable"})
            return reply("201 Created", {"event":asdict(event)})
        if method == "GET" and re.fullmatch(r"/api/tickets/TICKET-[0-9a-f]{32}/observation", path):
            try:
                observation = workflow.ticket_observation(principal, path.split("/")[3])
                return reply("200 OK", {"observation": observation, "training_approved": False})
            except PermissionError:
                return reply("403 Forbidden", {"error":"operation_denied"})
            except (sqlite3.Error, OSError):
                return reply("503 Service Unavailable", {"error":"workflow_unavailable"})
        if method == "GET" and re.fullmatch(r"/api/tickets/TICKET-[0-9a-f]{32}/photo", path):
            try:
                photo = workflow.ticket_photo(principal, path.split("/")[3])
            except PermissionError:
                return reply("403 Forbidden", {"error":"operation_denied"})
            except (sqlite3.Error, OSError):
                return reply("503 Service Unavailable", {"error":"workflow_unavailable"})
            return reply("200 OK", photo, "image/png")
        if method == "GET" and path == "/api/tasks":
            try:
                return reply("200 OK", {"tasks":present_tasks(principal,workflow.task_view(principal))})
            except (sqlite3.Error, OSError):
                return reply("503 Service Unavailable", {"error":"workflow_unavailable"})
        if method == "GET" and path == "/api/monitoring":
            if principal.role not in {Role.ADMIN, Role.MANAGER} or principal.organisation != "DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden", {"error":"operation_denied"})
            return reply("200 OK", telemetry.snapshot())
        if path == "/api/sources":
            if principal.role not in {Role.TECHNICIAN, Role.MANAGER, Role.ADMIN} or principal.organisation != "DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden", {"error":"operation_denied"})
            if method != "GET":
                return reply("405 Method Not Allowed", {"error":"read_only"})
            try:
                catalog = json.loads(Path(__file__).with_name("source_catalog.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return reply("503 Service Unavailable", {"error":"catalog_unavailable"})
            return reply("200 OK", {"scope":"research_source_registry","sources":catalog})
        if path == "/api/audio":
            if principal.role not in {Role.TECHNICIAN, Role.MANAGER, Role.ADMIN} or principal.organisation != "DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden", {"error":"operation_denied"})
            if method != "GET":
                return reply("405 Method Not Allowed", {"error":"read_only"})
            try:
                result=read_mimii_samples()
            except (OSError,ValueError,TypeError,KeyError,EOFError):
                return reply("503 Service Unavailable", {"error":"approved_source_unavailable"})
            return reply("200 OK",result)
        if path == "/api/ai4i":
            if principal.role not in {Role.TECHNICIAN, Role.MANAGER, Role.ADMIN} or principal.organisation != "DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden", {"error":"operation_denied"})
            if method != "GET":
                return reply("405 Method Not Allowed", {"error":"read_only"})
            if ai4i_csv is None:
                return reply("503 Service Unavailable", {"error":"approved_source_unavailable"})
            try:
                result = read_ai4i_snapshot(ai4i_csv)
            except (OSError, ValueError, UnicodeError, KeyError):
                return reply("503 Service Unavailable", {"error":"approved_source_unavailable"})
            return reply("200 OK", result)
        if path == "/api/multimodal":
            if principal.role not in {Role.TECHNICIAN, Role.MANAGER, Role.ADMIN} or principal.organisation != "DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden", {"error":"operation_denied"})
            if method != "GET":
                return reply("405 Method Not Allowed", {"error":"read_only"})
            if lake_dir is None:
                return reply("503 Service Unavailable", {"error":"snapshot_unavailable","status":"unknown"})
            try:
                result = read_multimodal_snapshot(lake_dir)
            except (OSError, ValueError, UnicodeError):
                return reply("503 Service Unavailable", {"error":"snapshot_unavailable","status":"unknown"})
            return reply("200 OK", result)
        if path=="/api/lab/fleet" or path.startswith("/api/lab/fleet/"):
            if principal.role not in {Role.ADMIN,Role.MANAGER,Role.TECHNICIAN} or principal.organisation!="DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden",{"error":"operation_denied"})
            if method!="GET":return reply("405 Method Not Allowed",{"error":"read_only"})
            from .fleet_scenarios import catalogue,scenario,evaluate
            try:
                if path=="/api/lab/fleet":return reply("200 OK",catalogue())
                if path=="/api/lab/fleet/evaluation":return reply("200 OK",evaluate())
                _,_,_,_,device,label,variant=path.split("/")
                return reply("200 OK",scenario(device,label,int(variant)))
            except (ValueError,TypeError):return reply("400 Bad Request",{"error":"invalid_scenario"})
        if path=="/api/lab/multimodal" or path.startswith("/api/lab/multimodal/"):
            if principal.role not in {Role.ADMIN,Role.MANAGER,Role.TECHNICIAN} or principal.organisation!="DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden",{"error":"operation_denied"})
            if method!="GET":
                return reply("405 Method Not Allowed",{"error":"read_only"})
            try:
                if path=="/api/lab/multimodal":
                    return reply("200 OK",multimodal_training_lab.evaluate())
                modality,label,index=path.split("/")[-3:]
                return reply("200 OK",multimodal_training_lab.example(modality,label,int(index)))
            except (ValueError,TypeError):
                return reply("400 Bad Request",{"error":"invalid_sample"})
        if path == "/api/quality/status":
            if principal.role not in {Role.TECHNICIAN, Role.MANAGER, Role.ADMIN} or principal.organisation != "DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden", {"error":"operation_denied"})
            if method != "GET":
                return reply("405 Method Not Allowed", {"error":"read_only"})
            sources = []
            for name, configured, reader, count_key, scope in (
                ("AI4I 2020", ai4i_csv, read_ai4i_snapshot, "rows", "industrial_synthetic_non_medical"),
                ("Bronze/Silver/Gold", lake_dir, read_multimodal_snapshot, "objects", "synthetic_only"),
            ):
                row = {"source":name,"scope":scope,"state":"not_connected","count":None}
                if configured is not None:
                    try:
                        validated = reader(configured)
                        row.update(state="verified",count=validated[count_key])
                    except (OSError,ValueError,TypeError,UnicodeError,KeyError):
                        row["state"] = "rejected"
                sources.append(row)
            audio={"source":"MIMII · audio industriel","scope":"industrial_fan_non_medical","state":"rejected","count":None}
            try:
                recordings=read_mimii_samples()
                audio.update(state="verified",count=len(recordings["samples"]))
            except (OSError,ValueError,TypeError,KeyError):
                pass
            sources.append(audio)
            return reply("200 OK", {"checked_utc":datetime.now(timezone.utc).isoformat(),
                                   "sources":sources,"research":research_evidence(),"live_medical_connected":False,
                                   "training_approved":False})
        if method == "GET" and path == "/api/quality":
            if principal.role not in {Role.TECHNICIAN, Role.MANAGER, Role.ADMIN} or principal.organisation != "DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden", {"error":"operation_denied"})
            return reply("200 OK", inspect_batch([FIXTURE,dict(FIXTURE),{**FIXTURE,"Torque [Nm]":"invalid"}],SOURCE_AI4I))
        if path.startswith("/api/planning"):
            # Planification de maintenance: synthetic weekly plan + append-only human decisions.
            if not planning.can_view(principal):
                return reply("403 Forbidden", {"error":"operation_denied"})
            names = technician_names()
            technical = principal.role in {Role.ADMIN, Role.MANAGER, Role.TECHNICIAN}
            def present_slot(slot):
                who = slot.get("technician")
                out = {k: slot[k] for k in ("id","kind","equipment_id","title","start","minutes","state","origin","version")}
                out["equipment"] = planning.DEVICE.get(slot.get("equipment_id"))
                out["technician"] = None if who is None else (
                    {"id": technician_handle(who), "name": names.get(who, "compte retiré"), "is_me": who == principal.identity}
                    if technical else {"name": "Technicien biomédical", "is_me": False})
                out["actions"] = planning.allowed_actions(principal, slot)
                if technical:
                    if slot.get("basis"):
                        out["basis"] = slot["basis"]
                        out["proposal_id"] = slot.get("proposal_id")
                    if slot.get("parts"):
                        out["parts"] = [stock_by_sku.get(sku, {"sku": sku}) for sku in slot["parts"]]
                    out["history"] = [{"action": h["action"], "role": h["role"], "timestamp_utc": h["timestamp_utc"],
                                       "data": h["data"], "technician": None if h["technician"] is None else names.get(h["technician"], "compte retiré")}
                                      for h in slot.get("history", [])]
                    for key in ("note", "reason"):
                        if slot.get(key):
                            out[key] = slot[key]
                if slot.get("dossier_id") in dossiers:
                    out["dossier"] = dossiers[slot["dossier_id"]]
                return out
            now = datetime.now(PLANNING_TZ).replace(tzinfo=None, second=0, microsecond=0)
            today = now.date()
            stock = inventory.snapshot(principal)["items"] if principal.role in INVENTORY_READ_ROLES else None
            stock_by_sku = {i["sku"]: {k: i[k] for k in ("sku", "label", "quantity", "minimum")} for i in stock or ()}
            dossiers = {t["resource_id"]: {"id": t["resource_id"], "kind": t["kind"], "state": t["state"]}
                        for t in workflow.task_view(principal)}
            ai_devices = replay(principal, 7)["devices"] if planning.can_see_proposals(principal) else []
            context = {"now": now, "devices": ai_devices, "stock": stock, "dossiers": set(dossiers)}
            def present_proposal(p):
                who = p["technician"]
                return dict(p, equipment=planning.DEVICE.get(p["equipment_id"]),
                            technician=None if who is None else {"id": technician_handle(who), "name": names.get(who, "compte retiré"),
                                                                 "is_me": who == principal.identity},
                            can_decide=planning.can_create(principal))
            if method == "GET":
                match = re.fullmatch(r"/api/planning/(\d{4}-\d{2}-\d{2})/(\d{1,2})", path)
                try:
                    if not match:
                        raise ValueError()
                    first = datetime.strptime(match.group(1), "%Y-%m-%d").date()
                    days = int(match.group(2))
                    if not 1 <= days <= planning.MAX_DAYS:
                        raise ValueError()
                except ValueError:
                    return reply("400 Bad Request", {"error":"invalid_request"})
                try:
                    events = workflow.planning_events()
                except planning.PlanningUnavailable:
                    return reply("503 Service Unavailable", {"error":"planning_unavailable"})
                folded = [x for x in planning.fold(events, first, days) if planning.visible_slot(principal, x)]
                slots = [present_slot(x) for x in folded]
                devices = [planning.DEVICE[d[0]] for d in visible(principal)]
                suggested, covered = planning.proposals(ai_devices, events, set(names), now, stock) if ai_devices else ([], [])
                recent = [x for x in planning.fold(events, today - timedelta(days=7), 9) if planning.visible_slot(principal, x)]
                if principal.role == Role.TECHNICIAN:
                    recent = [x for x in recent if x.get("technician") == principal.identity]
                watch = [dict(a, technician=names.get(a["technician"], "compte retiré") if technical and a["technician"] else None)
                         for a in planning.alerts(recent, now)]
                availability = []
                if principal.role in {Role.ADMIN, Role.MANAGER}:
                    for ident, name in sorted(names.items(), key=lambda x: x[1]):
                        mine = [x for x in folded if x.get("technician") == ident and x["state"] != "cancelled"]
                        availability.append({"id": technician_handle(ident), "name": name,
                            "booked_minutes": sum(x["minutes"] for x in mine if x["kind"] != planning.ABSENCE),
                            "absent_minutes": sum(x["minutes"] for x in mine if x["kind"] == planning.ABSENCE),
                            "capacity_minutes": sum(1 for d in range(days) if (first + timedelta(days=d)).weekday() < 5)
                                                * (planning.DAY_END - planning.DAY_START)})
                return reply("200 OK", {"start": first.isoformat(), "days": days, "today": today.isoformat(),
                    "now": planning.fmt(now), "timezone": "Europe/Paris", "slots": slots, "kinds": list(planning.KINDS),
                    "equipment": devices, "can_create": planning.can_create(principal),
                    "can_declare_absence": principal.role in {Role.MANAGER, Role.TECHNICIAN},
                    "proposals": [present_proposal(p) for p in suggested], "covered": covered,
                    "alerts": watch, "availability": availability,
                    "dossiers": list(dossiers.values()) if planning.can_create(principal) else [],
                    "technicians": [{"id": technician_handle(i), "name": n} for i, n in sorted(names.items(), key=lambda x: x[1])]
                                   if principal.role == Role.MANAGER else [],
                    "scope": "synthetic_plan_and_human_decisions", "automatic_equipment_action": False})
            if method != "POST" or path != "/api/planning":
                return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
            try:
                data = json_body()
                allowed_keys = {"action","slot_id","expected_version","kind","equipment_id","title","start","minutes","technician","note","reason",
                                "proposal_id","dossier_id"}
                if not set(data) <= allowed_keys:
                    raise ValueError()
                request_data = dict(data)
                if "technician" in data and data["technician"] is not None:
                    target = next((i for i in names if technician_handle(i) == data["technician"]), None)
                    if target is None:
                        raise ValueError()
                    request_data["technician"] = target
            except (ValueError, TypeError, UnicodeError, KeyError):
                return reply("400 Bad Request", {"error":"invalid_request"})
            try:
                event = workflow.planning_decide(lambda events: planning.decide(principal, events, request_data, set(names), today, context))
                if event["action"] == "dismiss_proposal":
                    return reply("200 OK", {"dismissed": event["slot_id"], "event_id": event["event_id"]})
                slot = next(x for x in planning.fold(workflow.planning_events()) if x["id"] == event["slot_id"])
            except PermissionError:
                return reply("403 Forbidden", {"error":"operation_denied"})
            except LookupError:
                return reply("404 Not Found", {"error":"unknown_slot"})
            except planning.PlanningConflict as conflict:
                return reply("409 Conflict", {"error": conflict.code, **conflict.detail})
            except planning.PlanningUnavailable:
                return reply("503 Service Unavailable", {"error":"planning_unavailable"})
            except OverflowError:
                return reply("409 Conflict", {"error":"planning_limit"})
            except (ValueError, TypeError) as error:
                reason = str(error) if re.fullmatch(r"[a-z ]{3,40}", str(error)) else "invalid input"
                return reply("400 Bad Request", {"error":"invalid_request", "reason": reason})
            return reply("200 OK", {"slot": present_slot(slot), "event_id": event["event_id"]})
        if path == "/api/technicians":
            if method != "GET":
                return reply("405 Method Not Allowed", {"error":"method_not_allowed"})
            if principal.role != Role.MANAGER or principal.organisation != "DEMO" or "RAD" not in principal.services:
                return reply("403 Forbidden", {"error":"operation_denied"})
            return reply("200 OK", {"technicians":[{"id":technician_handle(identity),"name":name}
                                                   for identity,name in sorted(technician_names().items(), key=lambda x:x[1])]})
        if method == "POST" and path == "/api/assign":
            if env.get("CONTENT_TYPE","").split(";")[0] != "application/json":
                return reply("415 Unsupported Media Type", {"error":"json_required"})
            try:
                n=int(env.get("CONTENT_LENGTH",""))
                if not 0 < n <= MAX_BODY:
                    raise ValueError()
                data=json.loads(env["wsgi.input"].read(n))
                if not isinstance(data,dict) or not {"resource_id","technician"} <= set(data) <= {"resource_id","technician","expected_state"} or any(not isinstance(data.get(k),str) or not 1<=len(data[k])<=80 for k in data):
                    raise ValueError()
            except (ValueError,TypeError,UnicodeError):
                return reply("400 Bad Request", {"error":"invalid_request"})
            if principal.role != Role.MANAGER:
                return reply("403 Forbidden", {"error":"operation_denied"})
            target=next((identity for identity in technician_names() if technician_handle(identity)==data["technician"]),None)
            if target is None:
                return reply("400 Bad Request", {"error":"invalid_assignee"})
            try:
                event=workflow.assign(principal,data["resource_id"],target,**({"expected_state":data["expected_state"]} if "expected_state" in data else {}))
            except StaleState:
                return reply("409 Conflict", {"error":"stale_state"})
            except PermissionError:
                return reply("403 Forbidden", {"error":"operation_denied"})
            except AssignmentUnavailable:
                return reply("503 Service Unavailable", {"error":"assignment_unavailable"})
            except ValueError as exc:
                return reply("400 Bad Request", {"error":"already_assigned" if "already" in str(exc) else "invalid_assignee"})
            except (sqlite3.Error, OSError):
                return reply("503 Service Unavailable", {"error":"workflow_unavailable"})
            return reply("200 OK", {"event":asdict(event),"assignee":technician_names().get(target)})
        if method == "POST" and path == "/api/advance":
            if env.get("CONTENT_TYPE","").split(";")[0] != "application/json":
                return reply("415 Unsupported Media Type", {"error":"json_required"})
            try:
                n=int(env.get("CONTENT_LENGTH",""))
                if not 0 < n <= MAX_BODY:
                    raise ValueError()
                data=json.loads(env["wsgi.input"].read(n))
                if not isinstance(data,dict) or not {"resource_id","action"} <= set(data) <= {"resource_id","action","quote_cents","expected_state"} or any(not isinstance(data[k],str) or not 1<=len(data[k])<=80 for k in ("resource_id","action")):
                    raise ValueError()
                if "expected_state" in data and (not isinstance(data["expected_state"],str) or not 1<=len(data["expected_state"])<=80):
                    raise ValueError()
                if "quote_cents" in data and type(data["quote_cents"]) is not int:
                    raise ValueError()
            except (ValueError,TypeError,UnicodeError):
                return reply("400 Bad Request", {"error":"invalid_request"})
            if data["action"]=="submit" and "quote_cents" not in data:
                # A supplier quote without an amount cannot be reviewed by finance.
                return reply("400 Bad Request", {"error":"quote_amount_required"})
            try:
                # expected_state is optional for backward compatibility; when sent, a
                # dossier changed by someone else is refused instead of advanced.
                kwargs={"expected_state":data["expected_state"]} if "expected_state" in data else {}
                event=workflow.advance(principal,data["resource_id"],data["action"],quote_cents=data.get("quote_cents"),**kwargs)
            except ValueError:
                return reply("400 Bad Request", {"error":"invalid_quote"})
            except StaleState:
                return reply("409 Conflict", {"error":"stale_state"})
            except PermissionError:
                return reply("403 Forbidden", {"error":"operation_denied"})
            except (sqlite3.Error, OSError):
                return reply("503 Service Unavailable", {"error":"workflow_unavailable"})
            return reply("200 OK", {"event":asdict(event)})
        return reply("404 Not Found", {"error":"not_found"})
    # Read-only diagnostic for tests: sizes of the live session table and of the
    # renewal start times (the latter must never exceed the former).
    app.session_table_sizes = lambda: (len(sessions), len(session_started))
    if identity_state is None:
        return app

    # Load authorization state before each API call, including after a
    # redeploy. Persist identity mutations before exposing their response.
    mutation_paths={"/api/login","/api/register","/api/account-requests",
                    "/api/account-decisions","/api/invitations",
                    "/api/registered-accounts","/api/session","/api/session/renew","/api/accounts","/api/profile/sessions","/api/profile/password"}
    def durable_app(env,start_response):
        path=env.get("PATH_INFO","")
        if not path.startswith("/api/") or path=="/api/auth/email/status":
            return app(env,start_response)
        with identity_lock:
            try:
                revision,state=identity_state.load()
                restore_identity_state(state)
                before=encode_identity_state()
                response=[]
                payload=list(app(env,lambda status,headers:response.append((status,headers))))
                if (path in mutation_paths or path.startswith("/api/auth/email/")) and env.get("REQUEST_METHOD")!="GET":
                    after=encode_identity_state()
                    if after!=before:
                        identity_state.save(revision,after)
            except (sqlite3.Error,OSError,ValueError,TypeError,KeyError):
                body=b'{"error":"identity_state_unavailable"}'
                start_response("503 Service Unavailable",[("Content-Type","application/json"),("Content-Length",str(len(body))),("Cache-Control","no-store"),("X-Content-Type-Options","nosniff")])
                return [body]
            start_response(*response[0])
            return payload
    durable_app.session_table_sizes = app.session_table_sizes
    return durable_app

class QuietHandler(WSGIRequestHandler):
    def log_message(self, format, *args):
        pass

def main():
    parser = argparse.ArgumentParser(description="Local synthetic demo only")
    parser.add_argument("--state-dir", help="Dedicated local directory for synthetic SQLite state (omit for memory)")
    parser.add_argument("--lake-dir", help="Existing dedicated synthetic Bronze/Silver/Gold directory; read-only API")
    parser.add_argument("--ai4i-csv", help="Local AI4I CSV with exact approved UCI SHA-256; read-only")
    parser.add_argument("--demo-password-login",action="store_true",help="Enable public demo credentials on loopback only; not production")
    args = parser.parse_args()
    workflow = SQLiteDemoWorkflow(args.state_dir) if args.state_dir else DemoWorkflow()
    tokens, identities = make_credentials()
    directory = Path(tempfile.mkdtemp(prefix="rcs-demo-"))
    credentials = directory / "tokens.json"
    with credentials.open("x", encoding="utf-8") as f:
        credentials.chmod(0o600)
        json.dump(tokens,f,indent=2)
    print("DEMO SYNTHETIQUE — http://127.0.0.1:8765")
    print("Jetons éphémères locaux (ne pas partager ni versionner) :",credentials)
    if args.demo_password_login:
        print("Compte de démonstration local : admin / "+DEMO_PASSWORD,flush=True)
    try:
        with make_server("127.0.0.1",8765,make_app(identities, workflow, lake_dir=args.lake_dir, ai4i_csv=args.ai4i_csv,demo_password_login=args.demo_password_login),handler_class=QuietHandler) as server:
            server.serve_forever()
    finally:
        credentials.unlink(missing_ok=True)
        directory.rmdir()

if __name__=="__main__":
    main()
