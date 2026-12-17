"""TLS socket recipe of the actual Render gateway, loopback only.
This emulates the managed ingress; it does not certify Render or public DNS.
"""
import argparse
import http.client
import json
from pathlib import Path
import secrets
import ssl
import subprocess
import sys
import tempfile
import threading
from urllib.parse import urlencode
from wsgiref.simple_server import WSGIRequestHandler, make_server
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from rcs.demo_api import make_app, make_credentials, DEMO_PASSWORD, DEMO_USERNAMES
from rcs.render_gateway import make_render_gateway

HOST='rcs-test.onrender.com'
ORIGIN='https://'+HOST

class ManagedTLS(WSGIRequestHandler):
    def log_message(self,*args): pass
    def get_environ(self):
        env=super().get_environ()
        assert isinstance(self.connection,ssl.SSLSocket)
        env['HTTP_X_FORWARDED_PROTO']='https'
        return env

def run():
    key=secrets.token_urlsafe(32)
    passwords={name:secrets.token_urlsafe(32) for name in DEMO_USERNAMES.values()}
    _,identities=make_credentials()
    gateway=make_render_gateway(make_app(identities,private_preview_passwords=passwords),HOST,key)
    with tempfile.TemporaryDirectory() as temp:
        cert=Path(temp)/'cert.pem';private=Path(temp)/'key.pem'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-sha256','-nodes','-days','1','-subj','/CN=127.0.0.1','-addext','subjectAltName=IP:127.0.0.1','-keyout',str(private),'-out',str(cert)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
        server_context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);server_context.minimum_version=ssl.TLSVersion.TLSv1_2;server_context.load_cert_chain(cert,private)
        context=ssl.create_default_context(cafile=str(cert));context.minimum_version=ssl.TLSVersion.TLSv1_2
        with make_server('127.0.0.1',0,gateway,handler_class=ManagedTLS) as server:
            server.socket=server_context.wrap_socket(server.socket,server_side=True)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            def call(path,body=None,cookie=None,token=None,headers=None):
                values={'Host':HOST,'Origin':ORIGIN}
                if body is not None:
                    values['Content-Type']='application/x-www-form-urlencoded' if path=='/preview/access' else 'application/json'
                    body=urlencode(body) if path=='/preview/access' else json.dumps(body)
                if cookie:values['Cookie']=cookie
                if token:values['Authorization']='Bearer '+token
                values.update(headers or {})
                conn=http.client.HTTPSConnection('127.0.0.1',server.server_port,context=context,timeout=10)
                try:
                    conn.connect();tls=conn.sock.version();conn.request('GET' if body is None else 'POST',path,body=body,headers=values)
                    response=conn.getresponse();return response.status,response.read(),dict(response.getheaders()),tls
                finally:conn.close()
            try:
                health=call('/healthz');assert health[0]==200
                assert health[3] in ('TLSv1.2','TLSv1.3')
                private_routes={p:call(p)[0] for p in ['/demo.js','/api/me','/api/accounts','/media/SIM-001.jpg','/media/CT-VID-01.webm','/readyz']}
                assert set(private_routes.values())=={401}
                assert call('/preview/access',{'key':'wrong'})[0]==403
                assert call('/preview/access',{'key':key},headers={'Origin':'https://other.invalid'})[0]==403
                gate=call('/preview/access',{'key':key});assert gate[0]==303
                assert 'Secure; HttpOnly; SameSite=Strict' in gate[2]['Set-Cookie']
                cookie=gate[2]['Set-Cookie'].split(';')[0]
                assert call('/demo.js',cookie=cookie+'0')[0]==401
                assert call('/demo.js',cookie=cookie,headers={'Host':'other.invalid'})[0]==403
                assert call('/api/login',{'username':'admin','password':DEMO_PASSWORD},cookie=cookie)[0]==401
                roles={}
                for name in DEMO_USERNAMES.values():
                    code,raw,headers,_=call('/api/login',{'username':name,'password':passwords[name]},cookie=cookie)
                    assert code==200 and headers['Strict-Transport-Security']=='max-age=31536000'
                    token=json.loads(raw)['session_token']
                    account=call('/api/accounts',cookie=cookie,token=token)[0];assert account==(200 if name=='admin' else 403)
                    assert call('/api/me',token=token)[0]==401
                    roles[name]={'login':code,'accounts':account,'no_gate':401}
                video=call('/media/MRI-PHANTOM-01.webm',cookie=cookie,headers={'Range':'bytes=0-31'});assert video[0]==206 and len(video[1])==32
                untrusted=False
                conn=http.client.HTTPSConnection('127.0.0.1',server.server_port,timeout=10)
                try:conn.connect()
                except ssl.SSLCertVerificationError:untrusted=True
                finally:conn.close()
                assert untrusted
                return {'scope':'loopback_tls_emulated_managed_ingress','result':'PASS','tls':health[3],'certificate_validation':True,'untrusted_certificate_rejected':True,'hsts':True,'private_routes':private_routes,'role_count':len(roles),'roles':roles,'video_http_range':206,'public_dns_tested':False,'render_deployed':False,'secrets_persisted':False,'billing_verified':False}
            finally:server.shutdown();thread.join(timeout=3)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path);a=p.parse_args();r=run()
    if a.out:a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(r,ensure_ascii=False))
