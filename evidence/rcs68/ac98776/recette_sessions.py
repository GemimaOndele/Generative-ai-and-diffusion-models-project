"""Depuis la racine du dépôt, exécuter python recette_sessions.py avec Python 3.12."""
import json, sys
from unittest.mock import patch
sys.path[:0] = ["src", "tests"]
from test_rcs_render_preview import RenderPreview, DEMO_USERNAMES

report = {"scope":"local_wsgi_synthetic_clock", "roles":{}}
for role, username in DEMO_USERNAMES.items():
    RenderPreview.setUpClass()
    r = RenderPreview()
    with patch('rcs.render_gateway.time.time',return_value=100000) as wall, patch('rcs.demo_api.time.monotonic',return_value=10000) as mono:
        code, raw, h = r.call('/connexion/api/login', {'username':username, 'password':r.passwords[username]})
        assert code == 200 and json.loads(raw)['role'] == role
        token = json.loads(raw)['session_token']
        first = cookie = h['Set-Cookie'].split(';')[0]
        for sec in (1500,3000,3601):
            wall.return_value, mono.return_value = 100000+sec, 10000+sec
            code, _, h = r.call('/api/session/renew',{},cookie,token)
            assert code == 200 and 'Secure; HttpOnly; SameSite=Strict' in h['Set-Cookie']
            cookie = h['Set-Cookie'].split(';')[0]
        assert r.call('/api/me',cookie=first,token=token)[0] == 401
        code,raw,_ = r.call('/api/me',cookie=cookie,token=token)
        assert code == 200 and json.loads(raw)['role'] == role
        accounts = r.call('/api/accounts',cookie=cookie,token=token)[0]
        assert accounts == (200 if username=='admin' else 403)
        assert r.call('/api/session',cookie=cookie,token=token,REQUEST_METHOD='DELETE')[0] == 200
        assert r.call('/api/me',cookie=cookie,token=token)[0] == 401
        report['roles'][role] = dict(login=200,renewals_s=[1500,3000,3601],expired_cookie=401,identity=200,accounts=accounts,logout=200,after_logout=401)
assert len(report['roles']) == 9
print(json.dumps(report,indent=2))
