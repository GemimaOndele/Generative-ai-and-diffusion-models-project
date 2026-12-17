import io
import json
import secrets
import unittest
from wsgiref.util import setup_testing_defaults
from rcs.demo_api import make_app,make_credentials,DEMO_PASSWORD,DEMO_USERNAMES
from rcs.preview_gateway import make_preview_gateway

class PrivatePreview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tokens,identities=make_credentials()
        cls.passwords={n:secrets.token_urlsafe(32) for n in DEMO_USERNAMES.values()}
        cls.edge=secrets.token_urlsafe(32)
        cls.app=make_preview_gateway(make_app(identities,private_preview_passwords=cls.passwords),"preview.example.invalid",cls.edge)

    def call(self,path="/",body=None,token=None,**overrides):
        env={}
        setup_testing_defaults(env)
        env.update(REMOTE_ADDR="127.0.0.1",HTTP_HOST="preview.example.invalid",HTTP_X_FORWARDED_PROTO="https",HTTP_X_RCS_EDGE_TOKEN=self.edge,HTTP_ORIGIN="https://preview.example.invalid",PATH_INFO=path)
        if body is not None:
            payload=json.dumps(body).encode()
            env.update(REQUEST_METHOD="POST",CONTENT_TYPE="application/json",CONTENT_LENGTH=str(len(payload)))
            env["wsgi.input"]=io.BytesIO(payload)
        if token is not None:
            env["HTTP_AUTHORIZATION"]="Bearer "+token
        env.update(overrides)
        response={}
        def start(status,headers,exc_info=None):
            response.update(status=int(status.split()[0]),headers=dict(headers))
        raw=b"".join(type(self).app(env,start))
        data=json.loads(raw) if response["headers"]["Content-Type"].startswith("application/json") else raw
        return response["status"],data,response["headers"]

    def test_boundary_denies_untrusted_requests(self):
        for changes in ({"HTTP_X_RCS_EDGE_TOKEN":""},{"HTTP_X_RCS_EDGE_TOKEN":"wrong"},{"REMOTE_ADDR":"192.0.2.1"},{"HTTP_HOST":"wrong.example.invalid"},{"HTTP_ORIGIN":"https://other.example.invalid"},{"HTTP_X_FORWARDED_PROTO":"http"}):
            self.assertEqual(self.call(**changes)[0],403)
        code,html,headers=self.call()
        self.assertEqual(code,200)
        self.assertNotIn(DEMO_PASSWORD.encode(),html)
        self.assertIn(b'id="open-login"',html)
        self.assertIn(b'Se connecter',html)
        self.assertNotIn(b'TEST PRIVE',html)
        self.assertEqual(headers["Strict-Transport-Security"],"max-age=31536000")
        self.assertEqual(headers["Cache-Control"],"no-store")
        self.assertEqual(self.call("/media_helpers.js")[0],200)

    def test_private_login_and_role_boundaries(self):
        self.assertEqual(self.call("/api/login",{"username":"admin","password":DEMO_PASSWORD})[0],401)
        self.assertEqual(self.call("/api/me",token=self.tokens["it_admin"])[0],401)
        code,r,_=self.call("/api/login",{"username":"technicien","password":self.passwords["technicien"]})
        self.assertEqual(code,200)
        token=r["session_token"]
        self.assertEqual(self.call("/api/me",token=token)[1]["role"],"biomedical_technician")
        self.assertEqual(self.call("/api/accounts",token=token)[0],403)
        code,r,_=self.call("/api/login",{"username":"admin","password":self.passwords["admin"]})
        self.assertEqual(code,200)
        admin=r["session_token"]
        self.assertEqual(self.call("/api/accounts",token=admin)[0],200)
        self.assertEqual(self.call("/api/session",token=admin,REQUEST_METHOD="DELETE")[0],200)
        self.assertEqual(self.call("/api/me",token=admin)[0],401)

    def test_incomplete_or_default_config_refused(self):
        _,identities=make_credentials()
        for bad in ({},dict.fromkeys(DEMO_USERNAMES.values(),DEMO_PASSWORD)):
            with self.assertRaises(ValueError):
                make_app(identities,private_preview_passwords=bad)
        with self.assertRaises(ValueError):
            make_preview_gateway(lambda e,s:[], "preview.example.invalid","short")
