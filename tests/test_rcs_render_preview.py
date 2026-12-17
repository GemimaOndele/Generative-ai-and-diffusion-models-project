import io
import json
import secrets
import unittest
from urllib.parse import urlencode
from wsgiref.util import setup_testing_defaults
from rcs.demo_api import make_app, make_credentials, DEMO_PASSWORD, DEMO_USERNAMES
from rcs.render_gateway import make_render_gateway, COOKIE

class RenderPreview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = secrets.token_urlsafe(32)
        cls.passwords = {n: secrets.token_urlsafe(32) for n in DEMO_USERNAMES.values()}
        cls.tokens, identities = make_credentials()
        cls.app = make_render_gateway(make_app(identities, private_preview_passwords=cls.passwords), 'rcs-test.onrender.com', cls.key)

    def call(self, path='/', body=None, cookie=None, token=None, **changes):
        env = {}; setup_testing_defaults(env)
        env.update(HTTP_HOST='rcs-test.onrender.com', HTTP_X_FORWARDED_PROTO='https', HTTP_ORIGIN='https://rcs-test.onrender.com', PATH_INFO=path)
        if body is not None:
            data = urlencode(body).encode() if path == '/preview/access' else json.dumps(body).encode()
            env.update(REQUEST_METHOD='POST', CONTENT_TYPE='application/x-www-form-urlencoded' if path == '/preview/access' else 'application/json', CONTENT_LENGTH=str(len(data)))
            env['wsgi.input'] = io.BytesIO(data)
        if cookie: env['HTTP_COOKIE'] = cookie
        if token: env['HTTP_AUTHORIZATION'] = 'Bearer ' + token
        env.update(changes)
        result = {}
        def start(status, headers, exc_info=None): result.update(status=int(status.split()[0]), headers=dict(headers))
        raw = b''.join(type(self).app(env, start))
        return result['status'], raw, result['headers']

    def gate(self):
        code, _, headers = self.call('/preview/access', {'key': self.key})
        self.assertEqual(code, 303)
        self.assertIn('Secure; HttpOnly; SameSite=Strict', headers['Set-Cookie'])
        return headers['Set-Cookie'].split(';')[0]

    def test_social_callback_is_bound_to_browser_and_one_time(self):
        from unittest.mock import patch
        _,identities=make_credentials()
        with patch("rcs.demo_api.ManagedEmailAuth") as factory:
            provider=factory.return_value
            provider.configured=True
            provider.start_social.return_value="https://accounts.google.com/o/oauth2/v2/auth"
            provider.exchange_social.return_value={"user":{"id":"subject-social","email":"social@example.invalid","emailVerified":True},"token":"provider-token"}
            app=make_render_gateway(make_app(identities,private_preview_passwords=self.passwords),"rcs-test.onrender.com",self.key)
            with patch.object(type(self),"app",app):
                code,raw,_=self.call("/connexion/api/auth/email/status",{})
                self.assertEqual(code,200)
                self.assertIn("google",json.loads(raw)["social_providers"])
                self.assertEqual(self.call("/connexion/api/auth/email/social-start",{"provider":"google","requested_role":"it_admin"})[0],403)
                code,raw,headers=self.call("/connexion/api/auth/email/social-start",{"provider":"google","requested_role":"operator"})
                self.assertEqual(code,200)
                cookie=headers["Set-Cookie"].split(";")[0]
                self.assertIn("HttpOnly; SameSite=Lax",headers["Set-Cookie"])
                state=cookie.split("=",1)[1]
                query=urlencode({"rcs_oauth_state":state,"neon_auth_session_verifier":"opaque-test-verifier-123"})
                self.assertEqual(self.call("/connexion",QUERY_STRING=query)[0],403)
                self.assertEqual(self.call("/connexion",cookie=cookie,QUERY_STRING=query)[0],200)
                body={"state":state,"verifier":"opaque-test-verifier-123"}
                self.assertEqual(self.call("/connexion/api/auth/email/social-finish",body)[0],403)
                self.assertEqual(self.call("/connexion/api/auth/email/social-finish",{**body,"state":"a"*43},cookie=cookie)[0],403)
                code,raw,_=self.call("/connexion/api/auth/email/social-finish",body,cookie=cookie)
                self.assertEqual(code,202)
                self.assertEqual(json.loads(raw)["status"],"pending_admin_approval")
                self.assertNotIn("session_token",json.loads(raw))
                self.assertEqual(self.call("/connexion/api/auth/email/social-finish",body,cookie=cookie)[0],401)
                provider.exchange_social.assert_called_once_with("opaque-test-verifier-123")

    def test_gate_blocks_every_private_route(self):
        self.assertEqual(self.call('/healthz')[0], 200)
        home_status, home, _ = self.call()
        self.assertEqual(home_status, 200)
        self.assertIn(b'id="public-home"', home)
        self.assertIn(b'/connexion/demo.js', home)
        self.assertNotIn('Clé de test'.encode(), home)
        self.assertNotIn(b'form action="/preview/access"', home)
        for path in ('/demo.js', '/api/me', '/api/accounts', '/media/CT-VID-01.webm', '/readyz'):
            self.assertEqual(self.call(path, token=self.tokens['it_admin'], HTTP_X_RCS_EDGE_TOKEN='forged')[0], 401)
        self.assertEqual(self.call('/preview/access', {'key': 'wrong'})[0], 403)
        self.assertEqual(self.call('/preview/access', {'key': self.key}, HTTP_ORIGIN='https://other.invalid')[0], 403)

    def test_safe_tracking_and_browser_origin(self):
        code, raw, headers = self.call()
        self.assertEqual(headers['Referrer-Policy'], 'no-referrer')
        self.assertIn("style-src 'self'", headers['Content-Security-Policy'])
        self.assertNotIn("unsafe-inline", headers['Content-Security-Policy'])
        code, _, headers = self.call(QUERY_STRING='utm_source=chatgpt.com')
        self.assertEqual((code, headers['Location']), (303, '/'))
        self.assertEqual(self.call(QUERY_STRING='next=https://other.invalid')[0], 403)
        self.assertEqual(self.call('/demo.js', QUERY_STRING='utm_source=x')[0], 403)
        self.assertEqual(self.call('/preview/access', {'key': self.key}, QUERY_STRING='utm_source=x')[0], 403)
        self.assertEqual(self.call('/preview/access', {'key': self.key}, HTTP_ORIGIN='null')[0], 403)
        self.assertIn('Clé non reconnue'.encode(), self.call('/preview/access', {'key':'incorrect'})[1])

    def test_cookie_and_role_separation(self):
        cookie = self.gate()
        self.assertEqual(self.call('/', cookie=cookie)[0], 200)
        self.assertNotIn(DEMO_PASSWORD.encode(), self.call('/', cookie=cookie)[1])
        self.assertEqual(self.call('/demo.js', cookie=cookie)[0], 200)
        self.assertEqual(self.call('/demo.js', cookie=cookie+'0')[0], 401)
        self.assertEqual(self.call('/demo.js', cookie=cookie, HTTP_HOST='other.invalid')[0], 403)
        self.assertEqual(self.call('/demo.js', cookie=cookie, HTTP_X_FORWARDED_PROTO='http')[0], 403)
        self.assertEqual(self.call('/api/login', {'username':'admin','password':DEMO_PASSWORD}, cookie=cookie)[0], 401)
        for name in DEMO_USERNAMES.values():
            code, raw, _ = self.call('/api/login', {'username':name,'password':self.passwords[name]}, cookie=cookie)
            self.assertEqual(code, 200, name)
            token = json.loads(raw)['session_token']
            self.assertEqual(self.call('/api/accounts', cookie=cookie, token=token)[0], 200 if name == 'admin' else 403, name)
            self.assertEqual(self.call('/api/me', token=token)[0], 401)
        self.assertEqual(self.call('/media/MRI-PHANTOM-01.webm', cookie=cookie, HTTP_RANGE='bytes=0-31')[0], 206)

    def test_home_direct_public_but_private_endpoints_still_protected(self):
        status, body, _ = self.call('/')
        self.assertEqual(status, 200)
        self.assertIn(b'id="public-home"', body)
        self.assertIn(b'id="open-login"', body)
        self.assertIn(b'/connexion/demo.js', body)
        self.assertNotIn('Clé de test'.encode(), body)
        self.assertEqual(self.call('/connexion/demo.js')[0], 200)
        self.assertEqual(self.call('/api/me')[0], 401)
        self.assertEqual(self.call('/api/accounts')[0], 401)
        self.assertEqual(self.call('/readyz')[0], 401)
        self.assertEqual(self.call('/demo.js')[0], 401)
        username = 'admin'
        code, raw, headers = self.call('/connexion/api/login', {'username': username, 'password': self.passwords[username]})
        self.assertEqual(code, 200)
        self.assertIn('Set-Cookie', headers)
        self.assertIn('session_token', json.loads(raw))

    def test_named_connection_requires_credentials_before_any_private_data(self):
        code, raw, _ = self.call('/connexion')
        self.assertEqual(code, 200)
        self.assertIn(b'/connexion/demo.js', raw)
        # Single sign-in form: no public list of test profiles, no credential in the page.
        self.assertIn(b'id="password-form"', raw)
        self.assertNotIn(b'id="demo-account-select"', raw)
        self.assertNotIn(b'id="auth-show-demo"', raw)
        for name in DEMO_USERNAMES.values():
            self.assertNotIn(('value="'+name+'"').encode(), raw)
            self.assertNotIn(self.passwords[name].encode(), raw)
        self.assertNotIn(DEMO_PASSWORD.encode(), raw)
        self.assertEqual(self.call('/connexion/demo.js')[0], 200)
        self.assertEqual(self.call('/connexion/api/accounts')[0], 401)
        self.assertEqual(self.call('/connexion/media/MRI-PHANTOM-01.webm')[0], 401)
        self.assertEqual(self.call('/connexion/media/CT-VID-01.webm')[0], 401)
        # The rotating video background and its controls are gone from the public pages.
        self.assertNotIn(b'login-scene', raw)
        self.assertIn(b'/connexion/rcs_brand.css', raw)
        self.assertEqual(self.call('/connexion/rcs_brand.css')[0], 200)
        self.assertEqual(self.call('/connexion/brand/mark.svg')[0], 200)
        self.assertEqual(self.call('/connexion/media/PORTAL-MRI.webm')[0],200)
        self.assertEqual(self.call('/connexion/media/PORTAL-CT.webm')[0],200)
        status, video, headers = self.call('/connexion/media/PORTAL-BIOMED-01.webm')
        self.assertEqual(status, 200)
        self.assertEqual(headers['Content-Type'], 'video/webm')
        self.assertEqual(len(video), 123842)
        self.assertEqual(headers['Accept-Ranges'], 'bytes')
        status, part, headers = self.call('/connexion/media/PORTAL-BIOMED-01.webm', HTTP_RANGE='bytes=0-31')
        self.assertEqual(status, 206)
        self.assertEqual(part, video[:32])
        self.assertEqual(headers['Content-Range'], 'bytes 0-31/123842')
        # Home hero: silent looping hospital scenes, self-hosted and integrity-checked.
        self.assertIn(b'/connexion/media/HOSP-HERO.webm', raw)
        self.assertIn(b'poster="/connexion/media/HOSP-HERO.jpg"', raw)
        for asset, ctype in (('HOSP-HERO.webm','video/webm'),('HOSP-HERO.mp4','video/mp4'),('HOSP-HERO.jpg','image/jpeg')):
            status, payload, headers = self.call('/connexion/media/'+asset)
            self.assertEqual((status, headers['Content-Type']), (200, ctype))
            self.assertLess(len(payload), 1_000_000)
        status, part, headers = self.call('/connexion/media/HOSP-HERO.mp4', HTTP_RANGE='bytes=0-15')
        self.assertEqual((status, headers['Content-Type'], len(part)), (206, 'video/mp4', 16))
        body = {'username':'admin', 'password':self.passwords['admin']}
        for origin in ('https://other.invalid', 'null', ''):
            self.assertEqual(self.call('/connexion/api/login', body, HTTP_ORIGIN=origin)[0], 403)
        code, _, headers = self.call('/connexion/api/login', {'username':'admin','password':DEMO_PASSWORD})
        self.assertEqual(code, 401)
        self.assertNotIn('Set-Cookie', headers)
        code, raw, headers = self.call('/connexion/api/login', body)
        self.assertEqual(code, 200)
        self.assertIn('Secure; HttpOnly; SameSite=Strict', headers['Set-Cookie'])
        cookie = headers['Set-Cookie'].split(';')[0]
        self.assertEqual(self.call('/api/accounts', cookie=cookie)[0], 401)
        self.assertEqual(self.call('/api/accounts', cookie=cookie, token=json.loads(raw)['session_token'])[0], 200)

    def test_configuration_rejects_bad_host_and_key(self):
        with self.assertRaises(ValueError): make_render_gateway(None, 'other.invalid', self.key)
        with self.assertRaises(ValueError): make_render_gateway(None, 'rcs-test.onrender.com', 'short')

    def test_gateway_tracks_successful_session_renewal(self):
        from unittest.mock import patch
        with patch("rcs.render_gateway.time.time", return_value=100000) as wall, \
             patch("rcs.demo_api.time.monotonic", return_value=10000) as mono:
            code, raw, headers = self.call('/connexion/api/login', {
                'username':'admin', 'password':self.passwords['admin']})
            self.assertEqual(code, 200)
            token = json.loads(raw)['session_token']
            original = cookie = headers['Set-Cookie'].split(';')[0]
            for seconds in (1500, 3000, 3601):
                wall.return_value = 100000 + seconds
                mono.return_value = 10000 + seconds
                status, _, denied = self.call('/api/session/renew', {}, cookie, 'invalid')
                self.assertNotEqual(status, 200)
                self.assertNotIn('Set-Cookie', denied)
                status, _, renewed = self.call('/api/session/renew', {}, cookie, token)
                self.assertEqual(status, 200)
                self.assertIn('Secure; HttpOnly; SameSite=Strict', renewed['Set-Cookie'])
                cookie = renewed['Set-Cookie'].split(';')[0]
            self.assertEqual(self.call('/api/accounts', cookie=original, token=token)[0], 401)
            self.assertEqual(self.call('/api/accounts', cookie=cookie, token=token)[0], 200)
            # A fresh gateway cookie cannot extend the application's eight-hour limit.
            for seconds in range(5100, 28800, 1500):
                wall.return_value = 100000 + seconds
                mono.return_value = 10000 + seconds
                status, _, renewed = self.call('/api/session/renew', {}, cookie, token)
                self.assertEqual(status, 200)
                cookie = renewed['Set-Cookie'].split(';')[0]
            wall.return_value = 100000 + 28801
            mono.return_value = 10000 + 28801
            status, _, expired = self.call('/api/session/renew', {}, cookie, token)
            self.assertIn(status, (401, 403))
            self.assertNotIn('Set-Cookie', expired)
            self.assertEqual(self.call('/api/accounts', cookie=cookie, token=token)[0], 401)
