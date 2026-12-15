"""Refonte UX/UI 2026-12: single sign-in (e-mail or username), account identity,
original brand assets and the public pages without video controls."""
import io
import json
from pathlib import Path
import sys
import unittest
from wsgiref.util import setup_testing_defaults
from wsgiref.validate import validator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rcs.demo_api import make_app, make_credentials, DEMO_PASSWORD, DEMO_USERNAMES, DEMO_EMAIL_DOMAIN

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

    def test_brand_assets_and_font_are_served_under_csp(self):
        for path, ctype in (("/rcs_brand.css", "text/css"), ("/brand/mark.svg", "image/svg+xml"), ("/brand/logo.svg", "image/svg+xml"), ("/brand/inter.woff2", "font/woff2")):
            code, payload, headers = self.call(path, raw=True)
            self.assertEqual(code, 200, path)
            self.assertTrue(headers["Content-Type"].startswith(ctype), path)
            self.assertIn("font-src 'self'", headers["Content-Security-Policy"])
            self.assertGreater(len(payload), 100)

    def test_public_page_has_single_form_and_no_video_controls(self):
        html = (UI / "demo_roles.html").read_text(encoding="utf-8")
        for removed in ("login-scene", "Pause vidéo", "Scène suivante", "Activer le son", "auth-show-demo", "demo-account-select", "Comptes de test", DEMO_PASSWORD):
            self.assertNotIn(removed, html)
        for kept in ('id="password-form"', 'id="email-show-recover"', 'id="email-show-signup"', 'id="public-home"', 'class="app-footer"', "Espace technique"):
            self.assertIn(kept, html)
        css = (UI / "rcs_brand.css").read_text(encoding="utf-8")
        self.assertNotIn("gradient(", css)
        self.assertNotIn("@keyframes", css)


if __name__ == "__main__":
    unittest.main()
