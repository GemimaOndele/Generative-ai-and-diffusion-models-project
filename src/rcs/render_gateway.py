"""Password-gated academic preview behind Render's managed HTTPS ingress.
No patient data, live inference, public demo credentials or machine commands.
"""
import hmac
import base64
import hashlib
import re
import secrets
import time
from collections import deque
from http.cookies import SimpleCookie, CookieError
from urllib.parse import parse_qs
from .preview_gateway import make_preview_gateway

COOKIE = 'rcs_preview_gate'
STYLE = "*{box-sizing:border-box}body{margin:0;min-height:100vh;background:radial-gradient(ellipse at 18% 20%,#26596a,#142b3c 52%,#0b1725);font:16px system-ui,sans-serif;color:#d9ecee;display:grid;grid-template-rows:auto 1fr auto}header,footer{padding:20px clamp(20px,5vw,70px)}header{display:flex;align-items:center;gap:12px;background:#102333;border-bottom:1px solid #335866}.mark{display:grid;place-items:center;width:44px;height:44px;background:#146a70;border:1px solid #62afaf;border-radius:12px;color:white;font-size:26px;font-weight:800}.brand{font-size:22px;font-weight:750}.brand span{color:#8de1d6}.tag{margin-left:auto;font-size:12px;color:#b1d5d5;letter-spacing:.1em}main{isolation:isolate;position:relative;display:grid;place-items:center;padding:32px 16px;overflow:hidden}.card{width:min(100%,460px);background:#fff;color:#152e3c;border-radius:20px;padding:clamp(24px,5vw,42px);box-shadow:0 24px 70px #081622aa;z-index:1}.eyebrow{color:#126c70;text-transform:uppercase;letter-spacing:.1em;font-size:12px;font-weight:750}h1{font-size:29px;line-height:1.15;margin:12px 0}p{line-height:1.55;color:#526673}label{display:block;font-weight:650;margin:22px 0 8px}input{width:100%;border:1px solid #b5c8cf;background:#f3f8f8;padding:14px;border-radius:9px;font:inherit}input:focus{outline:2px solid #087c80}button{width:100%;margin-top:14px;padding:14px;border:0;border-radius:9px;background:#08696c;color:#fff;font:inherit;font-weight:750;cursor:pointer}button:focus-visible{outline:3px solid #7bbfc0;outline-offset:3px}.notice{background:#fff0df;border:1px solid #d5ab73;color:#794314;padding:12px;border-radius:8px}.hint{font-size:13px;border-top:1px solid #dce5e8;padding-top:16px;margin-top:24px}.scene{position:absolute;inset:0;width:100%;height:100%;z-index:0;opacity:.38;pointer-events:none}.machine{animation:float 7s ease-in-out infinite;transform-box:fill-box;transform-origin:center}.monitor{animation-delay:-2s}.pump{animation-delay:-4s}.pulse{stroke-dasharray:240;animation:trace 3s linear infinite}@keyframes float{50%{transform:translateY(-13px)}}@keyframes trace{from{stroke-dashoffset:240}to{stroke-dashoffset:0}}footer{font-size:12px;color:#a6c4cf;text-align:center}@media(max-width:600px){.tag{display:none}.scene{opacity:.18}}@media(prefers-reduced-motion:reduce){.machine,.pulse{animation:none}}"
STYLE += (
    "body{background:#101820}.scene{display:none}.card{background:#1b2630;color:#dee8ee;"
    "border:1px solid #344653;border-radius:12px;box-shadow:none}.eyebrow{color:#9ccdc4}"
    "p,.hint{color:#b4c6cf}.hint{border-color:#344653}"
    "input{background:#111a23;border-color:#54707f;color:#dee8ee;color-scheme:dark}"
    "button{background:#33655f}.notice{background:#3e3426;border-color:#8d7449;color:#f0d7a4}"
)
STYLE += "a.direct-login{display:block;color:#9ccdc4;margin-top:16px;text-align:center}"
STYLE += ("body{background:linear-gradient(125deg,#eaf5f6,#f6f9fc 65%,#dcebf1);color:#183248}"
          "header{background:#fff;border-bottom:1px solid #dce5ed;color:#15394e}"
          ".brand span{color:#087b82}.mark{background:#087b82;border-color:#087b82}"
          ".tag{color:#466377}.card{background:#fff;color:#183248;border:1px solid #dce5ed;"
          "border-radius:16px;box-shadow:0 12px 40px #18394a16}"
          ".eyebrow{color:#087b82}p,.hint{color:#536b7d}.hint{border-color:#e0e8ee}"
          "input{background:#f8fafc;color:#183248;border-color:#bdcdd9;color-scheme:light}"
          "button{background:#087b82}.notice{background:#fff3dd;border-color:#ebc77e;color:#87550e}"
          "a.direct-login{color:#087b82}footer{color:#536b7d}")
STYLE_HASH = base64.b64encode(hashlib.sha256(STYLE.encode('utf-8')).digest()).decode('ascii')
PAGE_TEMPLATE = "<!doctype html><html lang=\"fr\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>RoboCare Sentinel | Préproduction privée</title><style>__STYLE__</style></head><body><header><span class=\"mark\">R</span><div class=\"brand\">RoboCare <span>Sentinel</span></div><span class=\"tag\">RECHERCHE · PRÉPRODUCTION</span></header><main><svg class=\"scene\" aria-hidden=\"true\" viewBox=\"0 0 1200 650\" preserveAspectRatio=\"xMidYMid slice\" fill=\"none\" stroke=\"#90d5db\" stroke-width=\"4\"><g class=\"machine\"><rect x=\"65\" y=\"115\" width=\"270\" height=\"330\" rx=\"100\" fill=\"#387a88\"/><ellipse cx=\"200\" cy=\"265\" rx=\"85\" ry=\"115\" fill=\"#102535\"/><path d=\"M197 325 L375 490 L282 520 L145 373 Z\" fill=\"#649fab\"/><path d=\"M110 445v45h190v-45\"/></g><g class=\"machine monitor\"><rect x=\"880\" y=\"100\" width=\"230\" height=\"145\" rx=\"15\" fill=\"#2b6978\"/><rect x=\"900\" y=\"121\" width=\"190\" height=\"103\" rx=\"6\" fill=\"#142d3e\"/><path class=\"pulse\" d=\"M910 178h30l12-24 13 46 15-65 12 43h80\" stroke=\"#a9f3cb\"/><path d=\"M995 245v105m-65 0h130\"/></g><g class=\"machine pump\"><path d=\"M1000 390v195m-65 0h130\"/><rect x=\"955\" y=\"407\" width=\"90\" height=\"105\" rx=\"9\" fill=\"#357988\"/><rect x=\"968\" y=\"420\" width=\"64\" height=\"28\" fill=\"#122d3c\"/><path d=\"M1005 512v35q0 20 25 20\"/></g></svg><section class=\"card\"><span class=\"eyebrow\">Accès sécurisé · Étape 1 sur 2</span><h1>Bienvenue sur RoboCare Sentinel</h1><p>Environnement de démonstration réservé aux testeurs autorisés. Données fictives et documentaires, sans usage clinique.</p>__NOTICE__<form action=\"/preview/access\" method=\"post\"><label for=\"key\">Clé de test</label><input id=\"key\" type=\"password\" name=\"key\" required maxlength=\"100\" autocomplete=\"current-password\"><button>Ouvrir la plateforme</button></form><a class=\"direct-login\" href=\"/connexion\">Me connecter avec mon compte</a><p class=\"hint\">Après validation, connectez-vous avec votre compte métier. Ne partagez jamais votre clé ni votre mot de passe.</p></section></main><footer>RoboCare Sentinel · Intelligence biomédicale · Projet académique</footer></body></html>"
def gate_page(notice=''):
    return PAGE_TEMPLATE.replace('__STYLE__', STYLE).replace('__NOTICE__', notice).encode('utf-8')
PAGE = gate_page()
INVALID_KEY = gate_page('<p class="notice" role="alert">Clé non reconnue. Vérifiez la valeur configurée dans Render et réessayez.</p>')
RATE_LIMIT = gate_page('<p class="notice" role="alert">Trop de tentatives. Réessayez dans une minute.</p>')



def make_azure_gateway(app, env, access_key, assistant_state=None):
    """Public Azure Container Apps DNS, exact origin, private academic preview."""
    name = env.get('CONTAINER_APP_NAME', '')
    suffix = env.get('CONTAINER_APP_ENV_DNS_SUFFIX', '')
    label = r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?'
    if (env.get('RCS_AZURE_APPROVED') != 'yes'
            or not re.fullmatch(label, name)
            or not re.fullmatch(rf'{label}\.{label}\.azurecontainerapps\.io', suffix)):
        raise ValueError('Azure preview requires approval and platform DNS metadata')
    return _managed_gateway(app, name + '.' + suffix, access_key, assistant_state)


def make_render_gateway(app, host, access_key, assistant_state=None):
    if not isinstance(host, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,62}\.onrender\.com', host):
        raise ValueError('Exact Render hostname required')
    return _managed_gateway(app, host, access_key, assistant_state)


def _managed_gateway(app, host, access_key, assistant_state):
    if not isinstance(access_key, str) or not re.fullmatch(r'[A-Za-z0-9_-]{43,100}', access_key):
        raise ValueError('Generated access key required')
    edge = secrets.token_urlsafe(32)
    instance = secrets.token_hex(16)
    # Stable only for the same operator secret; rotation invalidates gate cookies.
    signing = hmac.new(access_key.encode('ascii'), b'rcs-preview-gate-v1', hashlib.sha256).digest()
    internal = make_preview_gateway(app, host, edge)
    origin = 'https://' + host
    failures = deque(maxlen=20)
    connection_pages = {'/connexion': '/'}
    for asset in ('/demo.css', '/demo.js', '/media_helpers.js', '/equipment_ui.js', '/lia_local.js', '/planning_ui.js',
                  '/manifest.webmanifest', '/icon-192.png', '/icon-512.png',
                  '/media/SIM-001.jpg', '/media/SIM-002.jpg', '/media/SIM-005.jpg',
                  '/media/PORTAL-BIOMED-01.webm',
                  '/rcs_brand.css', '/brand/mark.svg', '/brand/mark-inverse.svg', '/brand/logo.svg', '/brand/inter.woff2',
                  '/media/SIM-003.jpg', '/media/SIM-004.jpg', '/media/SIM-007.jpg', '/brand/logo-signature.svg', '/brand/mark-mono.svg',
                  '/media/HOSP-HERO.webm', '/media/HOSP-HERO.mp4', '/media/HOSP-HERO.jpg'):
        connection_pages['/connexion' + asset] = asset
    # Public, licensed documentary intro only; preserve the private routes.
    connection_pages['/connexion/media/PORTAL-MRI.webm']='/media/MRI-PHANTOM-01.webm'
    connection_pages['/connexion/media/PORTAL-CT.webm']='/media/CT-VID-01.webm'
    connection_actions = {
        '/connexion/api/login': '/api/login',
        '/connexion/api/register': '/api/register',
        '/connexion/api/account-requests': '/api/account-requests',
    }

    connection_actions.update({'/connexion/api/auth/email/'+op:'/api/auth/email/'+op for op in ('status','signup','verify','resend','login','recover','reset','social-start','social-finish')})

    def through(env, start, path, direct_page=False):
        # The public allowlist enters the same protected application boundary.
        copied = dict(env)
        copied.update(REMOTE_ADDR='127.0.0.1', HTTP_X_RCS_EDGE_TOKEN=edge, PATH_INFO=path)
        copied.pop('HTTP_COOKIE', None)
        copied.pop('rcs.direct_login', None)
        if direct_page:
            copied['rcs.direct_login'] = True
        return internal(copied, start)
    def reply(start, code, payload, ctype='text/plain; charset=utf-8', extra=()):
        start(code, [('Content-Type', ctype), ('Content-Length', str(len(payload))),
                     ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff'),
                     ('X-Frame-Options', 'DENY'), ('Referrer-Policy', 'same-origin'),
                     ('Strict-Transport-Security', 'max-age=31536000'),
                     ('Content-Security-Policy', "default-src 'none'; style-src 'sha256-"+STYLE_HASH+"'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"), *extra])
        return [payload]
    def sign(value):
        return hmac.new(signing, value.encode('ascii'), hashlib.sha256).hexdigest()
    def session_cookie():
        body = str(int(time.time()) + 3600) + '.' + secrets.token_urlsafe(32)
        value = body + '.' + sign(body)
        return f'{COOKIE}={value}; Path=/; Max-Age=3600; Secure; HttpOnly; SameSite=Strict'

    def after_named_login(start):
        def respond(status, headers, exc_info=None):
            if status == '200 OK':
                headers = headers + [('Set-Cookie', session_cookie())]
            return start(status, headers, exc_info)
        return respond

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
    def oauth_state(env):
        try:
            raw=env.get("HTTP_COOKIE","")
            if len(raw)>4096:return ""
            item=SimpleCookie(raw).get("rcs_oauth_state")
            return item.value if item and re.fullmatch(r"[A-Za-z0-9_-]{43}",item.value) else ""
        except (CookieError,ValueError):
            return ""

    def gateway(env, start):
        path = env.get('PATH_INFO', '')
        method = env.get('REQUEST_METHOD', '')
        if path == '/healthz' and method == 'GET':
            extra = [('X-RCS-Instance', instance)]
            if assistant_state is not None:
                extra.append(('X-RCS-Assistant-State', assistant_state()))
            return reply(start, '200 OK', b'alive', extra=extra)
        if env.get('HTTP_HOST') != host or env.get('HTTP_X_FORWARDED_PROTO') != 'https' or env.get('HTTP_ORIGIN') not in (None, origin):
            return reply(start, '403 Forbidden', b'Access denied')
        query = env.get('QUERY_STRING', '')
        if query:
            # One exact OAuth callback, bound to a short-lived SameSite=Lax cookie.
            if method=="GET" and path=="/connexion" and len(query)<=4096:
                try:
                    fields=parse_qs(query,strict_parsing=True,max_num_fields=4)
                    if set(fields)=={"rcs_oauth_state","neon_auth_session_verifier"} and all(len(v)==1 for v in fields.values()):
                        state=fields["rcs_oauth_state"][0]
                        verifier=fields["neon_auth_session_verifier"][0]
                        if oauth_state(env) and hmac.compare_digest(state,oauth_state(env)) and re.fullmatch(r"[A-Za-z0-9._~+/=-]{16,2048}",verifier):
                            clean=dict(env,QUERY_STRING="")
                            return through(clean,start,"/",direct_page=True)
                        return reply(start,"403 Forbidden",b"Invalid or expired sign-in state")
                except ValueError:
                    pass
            if method == 'GET' and path in ('/', '/connexion') and len(query) <= 1024:
                try:
                    pairs = parse_qs(query, strict_parsing=True, max_num_fields=8, keep_blank_values=True)
                    if pairs and set(pairs) <= {'utm_source','utm_medium','utm_campaign','utm_content','utm_term','utm_id'}:
                        return reply(start, '303 See Other', b'', extra=(('Location', path),))
                except ValueError:
                    pass
            return reply(start, '403 Forbidden', b'Access denied')
        # The public landing page is the real RoboCare home, not a test-key gate.
        # Serve it through the same asset-rewriting path as /connexion; JS keeps
        # the home visible at / and opens sign-in only after a user action.
        if method == 'GET' and path == '/':
            return through(env, start, '/', direct_page=True)
        if method == 'GET' and path in connection_pages:
            return through(env, start, connection_pages[path], direct_page=(path == '/connexion'))
        if method == 'POST' and path in connection_actions:
            if env.get('HTTP_ORIGIN') != origin or env.get('CONTENT_TYPE', '').split(';')[0] != 'application/json':
                return reply(start, '403 Forbidden', b'Access denied')
            action = connection_actions[path]
            if action=="/api/auth/email/social-finish":
                state=oauth_state(env)
                if not state:return reply(start,"403 Forbidden",b"Invalid sign-in state")
                env=dict(env,HTTP_X_RCS_SOCIAL_STATE=state)
            return through(env, after_named_login(start) if action in ('/api/login','/api/auth/email/login','/api/auth/email/social-finish') else start, action)
        if path in {"/api/auth/email/social-start","/api/auth/email/social-finish"}:
            return reply(start,"403 Forbidden",b"Use the dedicated sign-in route")
        if path == '/preview/access' and method == 'POST':
            if env.get('HTTP_ORIGIN') != origin or env.get('CONTENT_TYPE', '').split(';')[0] != 'application/x-www-form-urlencoded':
                return reply(start, '403 Forbidden', b'Access denied')
            now = time.monotonic()
            while failures and now - failures[0] >= 60:
                failures.popleft()
            if len(failures) >= 20:
                return reply(start, '429 Too Many Requests', RATE_LIMIT, 'text/html; charset=utf-8', extra=(('Retry-After','60'),))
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
                return reply(start, '403 Forbidden', INVALID_KEY, 'text/html; charset=utf-8')
            return reply(start, '303 See Other', b'', extra=(('Location', '/'), ('Set-Cookie', session_cookie())))
        if not authenticated(env):
            return reply(start, '401 Unauthorized', b'Private preview')
        # Refresh the edge cookie only after a successful authenticated renewal.
        if path == '/api/session/renew' and method == 'POST':
            return through(env, after_named_login(start), path)
        return through(env, start, path)
    gateway.instance = instance
    return gateway
