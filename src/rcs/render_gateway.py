"""Password-gated academic preview behind Render's managed HTTPS ingress.
No patient data, live inference, public demo credentials or machine commands.
"""
import hmac
import hashlib
import re
import secrets
import time
from collections import deque
from http.cookies import SimpleCookie, CookieError
from urllib.parse import parse_qs
from .preview_gateway import make_preview_gateway

COOKIE = 'rcs_preview_gate'
PAGE = b'''<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RoboCare Sentinel | Test prive</title><h1>RoboCare Sentinel - preproduction privee</h1><p>Acces reserve aux testeurs autorises. Donnees fictives exclusivement.</p><form action="/preview/access" method="post"><label>Cle de test <input type="password" name="key" required maxlength="100" autocomplete="current-password"></label><button>Ouvrir la plateforme</button></form></html>'''


def make_render_gateway(app, host, access_key):
    if not isinstance(host, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,62}\.onrender\.com', host):
        raise ValueError('Exact Render hostname required')
    if not isinstance(access_key, str) or not re.fullmatch(r'[A-Za-z0-9_-]{43,100}', access_key):
        raise ValueError('Generated access key required')
    edge = secrets.token_urlsafe(32)
    signing = secrets.token_bytes(32)
    internal = make_preview_gateway(app, host, edge)
    origin = 'https://' + host
    failures = deque(maxlen=20)
    def reply(start, code, payload, ctype='text/plain; charset=utf-8', extra=()):
        start(code, [('Content-Type', ctype), ('Content-Length', str(len(payload))),
                     ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff'),
                     ('X-Frame-Options', 'DENY'), ('Referrer-Policy', 'no-referrer'),
                     ('Strict-Transport-Security', 'max-age=31536000'),
                     ('Content-Security-Policy', "default-src 'none'; form-action 'self'; frame-ancestors 'none'"), *extra])
        return [payload]
    def sign(value):
        return hmac.new(signing, value.encode('ascii'), hashlib.sha256).hexdigest()
    def authenticated(env):
        raw = env.get('HTTP_COOKIE', '')
        if len(raw) > 4096:
            return False
        try:
            cookie = SimpleCookie(raw).get(COOKIE)
            if cookie is None:
                return False
            val = cookie.value
            if not re.fullmatch(r'\d{1,12}\.[A-Za-z0-9_-]{43}\.[a-f0-9]{64}', val):
                return False
            body, signature = val.rsplit('.', 1)
            return int(body.split('.', 1)[0]) > int(time.time()) and hmac.compare_digest(sign(body), signature)
        except (CookieError, ValueError, UnicodeError):
            return False
    def gateway(env, start):
        path = env.get('PATH_INFO', '')
        method = env.get('REQUEST_METHOD', '')
        if path == '/healthz' and method == 'GET':
            return reply(start, '200 OK', b'alive')
        if env.get('HTTP_HOST') != host or env.get('HTTP_X_FORWARDED_PROTO') != 'https' or env.get('HTTP_ORIGIN') not in (None, origin) or env.get('QUERY_STRING'):
            return reply(start, '403 Forbidden', b'Access denied')
        if path == '/preview/access' and method == 'POST':
            if env.get('HTTP_ORIGIN') != origin or env.get('CONTENT_TYPE', '').split(';')[0] != 'application/x-www-form-urlencoded':
                return reply(start, '403 Forbidden', b'Access denied')
            now = time.monotonic()
            while failures and now - failures[0] >= 60:
                failures.popleft()
            if len(failures) >= 20:
                return reply(start, '429 Too Many Requests', b'Try again later')
            try:
                length = int(env.get('CONTENT_LENGTH', ''))
                if not 0 < length <= 256:
                    raise ValueError()
                values = parse_qs(env['wsgi.input'].read(length).decode('ascii'), strict_parsing=True, max_num_fields=1)
                key = values['key'][0]
                if set(values) != {'key'} or len(values['key']) != 1 or len(key) > 100 or not hmac.compare_digest(key.encode('utf-8'), access_key.encode('ascii')):
                    raise ValueError()
            except (ValueError, KeyError, UnicodeError):
                failures.append(now)
                return reply(start, '403 Forbidden', b'Access denied')
            body = str(int(time.time()) + 3600) + '.' + secrets.token_urlsafe(32)
            value = body + '.' + sign(body)
            return reply(start, '303 See Other', b'', extra=(('Location', '/'), ('Set-Cookie', f'{COOKIE}={value}; Path=/; Max-Age=3600; Secure; HttpOnly; SameSite=Strict')))
        if not authenticated(env):
            if path == '/' and method == 'GET':
                return reply(start, '200 OK', PAGE, 'text/html; charset=utf-8')
            return reply(start, '401 Unauthorized', b'Private preview')
        # Never accept a client-supplied internal edge credential or identity.
        copied = dict(env)
        copied.update(REMOTE_ADDR='127.0.0.1', HTTP_X_RCS_EDGE_TOKEN=edge)
        copied.pop('HTTP_COOKIE', None)
        return internal(copied, start)
    return gateway
