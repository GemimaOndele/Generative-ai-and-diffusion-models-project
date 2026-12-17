"""UX-02: session renewal with an absolute lifetime cap, expiry and sign-in feedback."""
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from wsgiref.util import setup_testing_defaults
from wsgiref.validate import validator

from rcs.demo_api import make_app, make_credentials, DEMO_PASSWORD, SESSION_MAX_SECONDS

UI = Path(__file__).resolve().parents[1] / "src" / "rcs" / "ui"


class FakeClock:
    def __init__(self):
        self.now = 10_000.0

    def __call__(self):
        return self.now


class SessionRenewalTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        patcher = patch("rcs.demo_api.time.monotonic", self.clock)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.tokens, identities = make_credentials()
        self.raw_app = make_app(identities, demo_password_login=True)
        self.app = validator(self.raw_app)

    def call(self, path, token=None, body=None, method=None):
        env = {}
        setup_testing_defaults(env)
        env.update(PATH_INFO=path, HTTP_HOST="127.0.0.1:8765", REMOTE_ADDR="127.0.0.1", QUERY_STRING="")
        if token:
            env["HTTP_AUTHORIZATION"] = "Bearer " + token
        if body is not None:
            raw = json.dumps(body).encode()
            env.update(REQUEST_METHOD="POST", CONTENT_TYPE="application/json", CONTENT_LENGTH=str(len(raw)))
            env["wsgi.input"] = io.BytesIO(raw)
        if method:
            env["REQUEST_METHOD"] = method
        status = []
        response = self.app(env, lambda code, headers, exc_info=None: status.append(code))
        try:
            payload = b"".join(response)
        finally:
            response.close()
        return int(status[0].split()[0]), json.loads(payload)

    def login(self, username="responsable"):
        code, body = self.call("/api/login", body={"username": username, "password": DEMO_PASSWORD})
        self.assertEqual(code, 200)
        self.assertEqual(body["expires_in"], 1800)
        return body["session_token"]

    def test_renew_slides_the_expiry(self):
        token = self.login()
        self.clock.now += 1700
        code, body = self.call("/api/session/renew", token, {})
        self.assertEqual((code, body["expires_in"], body["max_lifetime_s"]), (200, 1800, SESSION_MAX_SECONDS))
        self.clock.now += 1700  # beyond the original 1800 s, inside the renewed window
        self.assertEqual(self.call("/api/me", token)[0], 200)
        self.assertEqual(self.call("/api/profile/account", token)[1]["session_expires_in"], 100)

    def test_renew_start_times_never_outlive_sessions(self):
        for _ in range(30):
            token = self.login()
            self.assertEqual(self.call("/api/session/renew", token, {})[0], 200)
            self.assertEqual(self.call("/api/session", token, method="DELETE"), (200, {"status": "revoked"}))
            live, started = self.raw_app.session_table_sizes()
            self.assertEqual((live, started), (0, 0))
        # Expiry path: renewed session left to expire, then any request purges it.
        token = self.login()
        self.call("/api/session/renew", token, {})
        self.clock.now += SESSION_MAX_SECONDS + 10
        self.assertEqual(self.call("/api/session/renew", token, {})[0], 401)
        self.login()
        live, started = self.raw_app.session_table_sizes()
        self.assertLessEqual(started, live)

    def test_expired_session_cannot_be_renewed(self):
        token = self.login()
        self.clock.now += 1801
        self.assertEqual(self.call("/api/session/renew", token, {}), (401, {"error": "authentication_required"}))
        self.assertEqual(self.call("/api/me", token), (401, {"error": "authentication_required"}))

    def test_absolute_lifetime_cap(self):
        start = self.clock.now
        token = self.login()
        while self.clock.now + 1500 + 1800 <= start + SESSION_MAX_SECONDS:
            self.clock.now += 1500
            self.assertEqual(self.call("/api/session/renew", token, {})[1]["expires_in"], 1800)
        self.clock.now += 1500
        code, body = self.call("/api/session/renew", token, {})
        self.assertEqual(code, 200)
        self.assertEqual(body["expires_in"], int(start + SESSION_MAX_SECONDS - self.clock.now))
        self.assertLess(body["expires_in"], 1800)
        self.clock.now = start + SESSION_MAX_SECONDS - 30
        self.assertEqual(self.call("/api/session/renew", token, {}), (409, {"error": "session_max_lifetime"}))
        self.clock.now = start + SESSION_MAX_SECONDS + 1
        self.assertEqual(self.call("/api/me", token)[0], 401)

    def test_renew_requires_named_session_and_post(self):
        self.assertEqual(self.call("/api/session/renew", body={})[0], 401)
        token = self.login()
        self.assertEqual(self.call("/api/session/renew", token)[0], 405)
        # A raw bootstrap credential is not a session and cannot be renewed.
        self.assertEqual(self.call("/api/session/renew", self.tokens["biomedical_manager"], {}),
                         (403, {"error": "session_required"}))

    def test_renew_is_traced_for_admins(self):
        token = self.login()
        self.call("/api/session/renew", token, {})
        admin = self.login("admin")
        events = self.call("/api/sessions", admin)[1]
        self.assertIn("renew", json.dumps(events))

    def test_logout_revokes_renewed_session(self):
        token = self.login()
        self.assertEqual(self.call("/api/session/renew", token, {})[0], 200)
        self.assertEqual(self.call("/api/session", token, method="DELETE")[0], 200)
        self.assertEqual(self.call("/api/session/renew", token, {})[0], 401)

    def test_wrong_password_is_not_an_expiry(self):
        code, body = self.call("/api/login", body={"username": "responsable", "password": "wrong-password-x"})
        self.assertEqual((code, body), (401, {"error": "authentication_required"}))


class SignInUITests(unittest.TestCase):
    def test_token_stays_in_memory_and_expiry_is_handled(self):
        js = (UI / "demo_roles.js").read_text(encoding="utf-8")
        self.assertIn('"/api/session/renew"', js)
        self.assertIn("sessionExpired(", js)
        # Bearer token never written to web storage.
        for storage in ("localStorage.setItem(\"token", "sessionStorage.setItem(\"token",
                        "setItem(\"rcs-token", "setItem('token"):
            self.assertNotIn(storage, js)

    def test_sign_in_page_exposes_no_demo_password(self):
        # Refonte 2026-12: the nine accounts use the normal form; no credential is printed.
        html = (UI / "demo_roles.html").read_text(encoding="utf-8")
        self.assertNotIn("RoboCareDemo2026!", html)
        self.assertNotIn('id="demo-account-select"', html)
        self.assertIn('Adresse e-mail ou nom d’utilisateur', html)


if __name__ == "__main__":
    unittest.main()
