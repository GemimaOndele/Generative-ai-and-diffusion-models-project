"""Refonte UX/UI 2026-12: single sign-in (e-mail or username), account identity,
original brand assets and the public pages without video controls."""
import io
import json
from copy import deepcopy
from queue import Queue
from threading import Thread
from unittest.mock import patch
import secrets
from pathlib import Path
import sys
import unittest
from wsgiref.util import setup_testing_defaults
from wsgiref.validate import validator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rcs.demo_api import make_app, make_credentials, DEMO_PASSWORD, DEMO_USERNAMES, DEMO_EMAIL_DOMAIN
from rcs.demo_workflow import DemoWorkflow
from rcs.inventory_demo import Inventory

UI = Path(__file__).resolve().parents[1] / "src" / "rcs" / "ui"


class RefonteTests(unittest.TestCase):
    def setUp(self):
        _, identities = make_credentials()
        self.app = validator(make_app(identities, demo_password_login=True))

    def call(self, path, token=None, body=None, raw=False):
        env = {}
        setup_testing_defaults(env)
        env.update(PATH_INFO=path, HTTP_HOST="127.0.0.1:8765", REMOTE_ADDR="127.0.0.1", QUERY_STRING="")
        if token:
            env["HTTP_AUTHORIZATION"] = "Bearer " + token
        if body is not None:
            data = json.dumps(body).encode()
            env.update(REQUEST_METHOD="POST", CONTENT_TYPE="application/json", CONTENT_LENGTH=str(len(data)))
            env["wsgi.input"] = io.BytesIO(data)
        status, headers = [], []
        response = self.app(env, lambda code, hdrs, exc_info=None: (status.append(code), headers.extend(hdrs)))
        try:
            payload = b"".join(response)
        finally:
            response.close()
        return int(status[0].split()[0]), (payload if raw else json.loads(payload)), dict(headers)

    def login(self, identifier, password=DEMO_PASSWORD):
        return self.call("/api/login", body={"username": identifier, "password": password})

    def test_nine_accounts_sign_in_by_username_or_email_with_server_role(self):
        for role, username in DEMO_USERNAMES.items():
            for identifier in (username, username + "@" + DEMO_EMAIL_DOMAIN, username.upper() + "@" + DEMO_EMAIL_DOMAIN.upper()):
                code, body, _ = self.login(identifier)
                self.assertEqual(code, 200, identifier)
                # The role comes from the server, never from the form.
                self.assertEqual(body["role"], role, identifier)

    def test_wrong_or_unknown_identifiers_get_the_same_neutral_refusal(self):
        for identifier in ("responsable", "inconnu@" + DEMO_EMAIL_DOMAIN, "responsable@hopital.fr"):
            code, body, _ = self.login(identifier, "mauvais-mot-de-passe")
            self.assertEqual((code, body), (401, {"error": "authentication_required"}), identifier)
        for identifier in ("pas un e-mail@", "A" * 300, "x"):
            self.assertEqual(self.login(identifier)[0], 400, identifier)

    def test_account_shows_login_email_and_editable_first_and_last_name(self):
        token = self.login("technicien")[1]["session_token"]
        code, account, _ = self.call("/api/profile/account", token)
        self.assertEqual(code, 200)
        self.assertEqual(account["email"], "technicien@" + DEMO_EMAIL_DOMAIN)
        self.assertEqual((account["first_name"], account["last_name"]), ("", ""))
        code, saved, _ = self.call("/api/profile/identity", token, {"first_name": "Camille", "last_name": "Martin"})
        self.assertEqual(code, 200)
        self.assertEqual(saved["persistence"], "memory_until_restart")
        account = self.call("/api/profile/account", token)[1]
        self.assertEqual((account["first_name"], account["last_name"]), ("Camille", "Martin"))
        # Names never become a sign-in identifier.
        self.assertEqual(self.login("Camille Martin")[0], 400)
        self.assertEqual(self.call("/api/profile/identity", token, {"first_name": "x" * 81, "last_name": ""})[0], 400)
        self.assertEqual(self.call("/api/profile/identity", token, {"first_name": "A", "last_name": "B", "role": "it_admin"})[0], 400)
        self.assertEqual(self.call("/api/profile/identity", None, {"first_name": "A", "last_name": "B"})[0], 401)

    def test_account_request_accepts_first_and_last_name(self):
        code, _, _ = self.call("/api/account-requests", body={"username": "camille-m", "password": "Un-mot-de-passe-long", "requested_role": "operator", "first_name": "Camille", "last_name": "Martin"})
        self.assertEqual(code, 202)
        code, _, _ = self.call("/api/account-requests", body={"username": "camille-n", "password": "Un-mot-de-passe-long", "requested_role": "operator", "first_name": "", "last_name": "Martin"})
        self.assertEqual(code, 400)

    def test_rejected_display_name_does_not_follow_reused_username(self):
        admin=self.login("admin")[1]["session_token"]
        password="Un-mot-de-passe-long"
        username="personne-test"
        def request_profile(names):
            data={"username":username,"password":password,"requested_role":"operator",**names}
            self.assertEqual(self.call("/api/account-requests",body=data)[0],202)
            pending=self.call("/api/account-requests",admin)[1]["requests"]
            return next(row["id"] for row in pending if row["username"]==username)
        rejected=request_profile({"first_name":"Camille","last_name":"Martin"})
        self.assertEqual(self.call("/api/account-decisions",admin,{"request_id":rejected,"approve":False})[0],200)
        approved=request_profile({})
        self.assertEqual(self.call("/api/account-decisions",admin,{"request_id":approved,"approve":True})[0],200)
        token=self.login(username,password)[1]["session_token"]
        account=self.call("/api/profile/account",token)[1]
        self.assertEqual((account["first_name"],account["last_name"]),("",""))

    def test_approved_request_transfers_only_its_own_display_name(self):
        admin=self.login("admin")[1]["session_token"]
        password="Un-mot-de-passe-long"
        self.assertEqual(self.call("/api/account-requests",body={"username":"profil-neuf","password":password,"requested_role":"operator","first_name":"Lou","last_name":"Test"})[0],202)
        rows=self.call("/api/account-requests",admin)[1]["requests"]
        request_id=next(row["id"] for row in rows if row["username"]=="profil-neuf")
        self.assertEqual(self.call("/api/account-decisions",admin,{"request_id":request_id,"approve":True})[0],200)
        token=self.login("profil-neuf",password)[1]["session_token"]
        account=self.call("/api/profile/account",token)[1]
        self.assertEqual((account["first_name"],account["last_name"]),("Lou","Test"))
        for bad in (False,0,[],None):
            self.assertEqual(self.call("/api/profile/identity",token,{"first_name":bad,"last_name":""})[0],400)

    def test_profile_save_under_durable_identity_wrapper_does_not_deadlock(self):
        class FakeIdentityState:
            # Exercise the actual durable wrapper without a database or network.
            def __init__(self,store):
                self.revision=0
                self.state={}
            def load(self):
                return self.revision,deepcopy(self.state)
            def save(self,revision,state):
                if revision!=self.revision:
                    raise ValueError("revision")
                self.revision+=1
                self.state=deepcopy(state)
        workflow=DemoWorkflow()
        workflow.persistence="cloud_postgresql"
        workflow.store=object()
        inventory=Inventory()
        self.addCleanup(inventory.db.close)
        passwords={name:secrets.token_urlsafe(32) for name in DEMO_USERNAMES.values()}
        _,identities=make_credentials()
        with patch("rcs.demo_api.IdentityState",FakeIdentityState):
            self.app=validator(make_app(identities,workflow=workflow,inventory=inventory,private_preview_passwords=passwords))
        token=self.login("technicien",passwords["technicien"])[1]["session_token"]
        results=Queue()
        def save():
            try:
                results.put(self.call("/api/profile/identity",token,{"first_name":"Lou","last_name":"Test"}))
            except Exception as exc:
                results.put(exc)
        worker=Thread(target=save,daemon=True)
        worker.start()
        worker.join(timeout=10)
        self.assertFalse(worker.is_alive(),"nested identity lock blocked profile save")
        result=results.get_nowait()
        if isinstance(result,Exception):
            raise result
        self.assertEqual(result[0],200)
        account=self.call("/api/profile/account",token)[1]
        self.assertEqual((account["first_name"],account["last_name"]),("Lou","Test"))

    def test_brand_assets_and_font_are_served_under_csp(self):
        for path, ctype in (("/rcs_brand.css", "text/css"), ("/brand/mark.svg", "image/svg+xml"), ("/brand/logo.svg", "image/svg+xml"), ("/brand/inter.woff2", "font/woff2")):
            code, payload, headers = self.call(path, raw=True)
            self.assertEqual(code, 200, path)
            self.assertTrue(headers["Content-Type"].startswith(ctype), path)
            self.assertIn("font-src 'self'", headers["Content-Security-Policy"])
            self.assertGreater(len(payload), 100)

    def test_login_fields_support_password_managers(self):
        html = (UI / "demo_roles.html").read_text(encoding="utf-8")
        self.assertIn('<form id="password-form" method="post" novalidate>', html)
        self.assertIn('<input id="username" name="username" type="text" autocomplete="username"', html)
        self.assertIn('<input id="password" name="password" type="password" autocomplete="current-password"', html)

    def test_login_calls_follow_the_connection_route_on_any_host(self):
        js = (UI / "demo_roles.js").read_text(encoding="utf-8")
        self.assertIn("const servedViaConnexion=!!document.querySelector('script[src^=\"/connexion/\"]');", js)
        self.assertIn('||servedViaConnexion) && data &&', js)

    def test_public_page_has_single_form_and_no_video_controls(self):
        html = (UI / "demo_roles.html").read_text(encoding="utf-8")
        for removed in ("login-scene", "Pause vidéo", "Scène suivante", "Activer le son", "auth-show-demo", "demo-account-select", "Comptes de test", DEMO_PASSWORD):
            self.assertNotIn(removed, html)
        for kept in ('id="password-form"', 'id="email-show-recover"', 'id="email-show-signup"', 'id="public-home"', 'class="app-footer"', "Espace technique"):
            self.assertIn(kept, html)
        css = (UI / "rcs_brand.css").read_text(encoding="utf-8")
        self.assertNotIn("gradient(", css)
        self.assertNotIn("@keyframes", css)

    def test_cahier_header_footer_breadcrumb_and_public_english(self):
        html = (UI / "demo_roles.html").read_text(encoding="utf-8")
        js = (UI / "demo_roles.js").read_text(encoding="utf-8")
        # Header and footer zones required by the redesign brief (About, Contact).
        self.assertEqual(html.count('href="#a-propos"'), 3)
        self.assertIn('id="a-propos"', html)
        self.assertIn('id="footer-contact"', html)
        # No invented e-mail address in the public pages, not even as a placeholder.
        self.assertNotIn("@hopital", html)
        # Breadcrumb for detail levels, keeping #nav-current for existing recipes.
        self.assertIn('<nav class="breadcrumb" aria-label="Fil d’Ariane">', html)
        self.assertIn('id="nav-current"', html)
        self.assertIn('"rcs:detail"', (UI / "equipment_ui.js").read_text(encoding="utf-8"))
        # Signed-out visitors can switch the public pages to English.
        self.assertIn('id="public-locale"', html)
        self.assertIn('"rcs-public-locale"', js)
        for fr, en in (("La gestion biomédicale, simplifiée.", "Biomedical management, simplified."),
                       ("Adresse e-mail ou nom d’utilisateur", "Email address or username"),
                       ("Mentions légales", "Legal notice")):
            self.assertIn(json.dumps(fr, ensure_ascii=False) + ":", js.replace('": "', '":"'))
        # Priority view keeps 3 to 5 indicators: fill-in rule is present.
        self.assertIn('dataset.overview="essential"', js)


if __name__ == "__main__":
    unittest.main()
