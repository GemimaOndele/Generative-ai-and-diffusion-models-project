"""Real Chromium form submission through local TLS; no production secrets."""
import os, secrets, ssl, subprocess, tempfile, threading, sys, time
from pathlib import Path
from wsgiref.simple_server import make_server, WSGIRequestHandler
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.render_gateway import make_render_gateway
from rcs.demo_api import make_app, make_credentials, DEMO_USERNAMES
from playwright.sync_api import sync_playwright, expect
HOST="rcs-test.onrender.com"
key=secrets.token_urlsafe(32)
passwords={n:secrets.token_urlsafe(32) for n in DEMO_USERNAMES.values()}
_,identities=make_credentials()
gateway=make_render_gateway(make_app(identities,private_preview_passwords=passwords),HOST,key)
observed=[]
def verify_video_playback(player, label):
    # Poll through the locator; wait_for_function uses eval, prohibited by CSP.
    deadline=time.monotonic()+15
    while time.monotonic()<deadline:
        state=player.evaluate("(v) => ({width:v.videoWidth,duration:Number.isFinite(v.duration)?v.duration:0,error:v.error?v.error.code:0})")
        assert not state["error"], (label,state)
        if state["width"]>0 and state["duration"]>0:break
        time.sleep(.1)
    else:raise AssertionError((label,"metadata timeout",state))
    player.evaluate("(v) => {v.muted=true;return v.play()}")
    deadline=time.monotonic()+15
    try:
        while time.monotonic()<deadline:
            if player.evaluate("(v) => v.currentTime")>.1:break
            time.sleep(.1)
        else:raise AssertionError((label,"playback did not advance"))
    finally:player.evaluate("(v) => v.pause()")
    print("PASS video:",label,state["width"],state["duration"])
class Ingress(WSGIRequestHandler):
    def log_message(self,*args):pass
    def get_environ(self):
        env=super().get_environ()
        local="127.0.0.1:"+str(self.server.server_port)
        if env.get("HTTP_HOST")==local:env["HTTP_HOST"]=HOST
        if env.get("HTTP_ORIGIN")=="https://"+local:env["HTTP_ORIGIN"]="https://"+HOST
        env["HTTP_X_FORWARDED_PROTO"]="https"
        if env.get("PATH_INFO")=="/preview/access":observed.append(env.get("HTTP_ORIGIN"))
        return env
with tempfile.TemporaryDirectory() as tmp:
    cert=Path(tmp)/"cert.pem"; priv=Path(tmp)/"key.pem"
    subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=127.0.0.1","-keyout",str(priv),"-out",str(cert)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(cert,priv)
    with make_server("127.0.0.1",0,gateway,handler_class=Ingress) as server:
        server.socket=ctx.wrap_socket(server.socket,server_side=True)
        t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        url="https://127.0.0.1:"+str(server.server_port)
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.environ.get('RCS_CHROMIUM_PATH') or None)
                page=browser.new_page(ignore_https_errors=True)
                page.goto(url+"/?utm_source=chatgpt.com")
                expect(page.locator("h1")).to_have_text("Bienvenue sur RoboCare Sentinel")
                assert page.url==url+"/"
                expect(page.locator(".card")).to_have_css("background-color","rgb(255, 255, 255)")
                page.locator("#key").fill("incorrect")
                page.get_by_role("button",name="Ouvrir la plateforme").click()
                expect(page.get_by_role("alert")).to_contain_text("Clé non reconnue")
                page.locator("#key").fill(key)
                page.get_by_role("button",name="Ouvrir la plateforme").click()
                expect(page.locator("#password-form")).to_be_visible(timeout=15000)
                assert observed==["https://"+HOST,"https://"+HOST],observed
                cookie=next(c for c in page.context.cookies() if c["name"]=="rcs_preview_gate")
                assert cookie["secure"] and cookie["httpOnly"] and cookie["sameSite"]=="Strict"
                assert page.request.get(url+"/api/accounts").status==401
                direct = browser.new_page(ignore_https_errors=True)
                direct.goto(url + "/connexion")
                expect(direct.locator("#password-form")).to_be_visible(timeout=15000)
                expect(direct.locator("#key")).to_have_count(0)
                expect(direct.locator("#demo-account-select option")).to_have_count(10)
                direct.locator("#auth-show-login").click()
                expect(direct.locator("#email-login-form")).to_be_visible()
                direct.locator("#auth-show-demo").click()
                expect(direct.locator("#password-form")).to_be_visible()
                expect(direct.locator("#login-scene-video")).to_have_js_property("videoWidth", 470)
                manifest = direct.request.get(url + "/connexion/manifest.webmanifest")
                assert manifest.ok and manifest.json()["start_url"] == "/connexion"
                for icon in manifest.json()["icons"]:
                    assert direct.request.get(url + icon["src"]).ok
                output = Path("artifacts/professional-navigation")
                output.mkdir(parents=True, exist_ok=True)
                direct.screenshot(path=str(output / "connexion-par-compte.png"))
                assert direct.request.get(url + "/api/accounts").status == 401
                direct.locator("#username").fill("admin")
                direct.locator("#password").fill(passwords["admin"])
                direct.locator("#password-login").click()
                expect(direct.locator("#identity")).to_contain_text("Administrateur IT")
                expect(direct.locator("#dash-distribution figcaption").first).to_have_text("Répartition des dossiers")
                expect(direct.locator("#dash-distribution figure:not([data-decision-chart])")).to_have_count(8)
                expect(direct.locator("#dash-distribution figure[data-decision-chart=http_history]")).to_be_visible()
                expect(direct.locator("#dash-distribution figure[data-decision-chart=signal_history]")).to_be_visible()
                expect(direct.locator('#dash-distribution figure[data-chart-type="line"]:not([data-decision-chart])')).to_be_visible()
                expect(direct.locator('#dash-distribution figure[data-chart-type="radar"]')).to_be_visible()
                expect(direct.locator("#dash-distribution")).to_contain_text("Dossiers visibles par métier")
                # Validate actual decoding and playback, not merely the presence of a video tag.
                direct.locator("#nav-data").click()
                guided=direct.locator("#guided-video")
                expect(guided).to_be_visible()
                expect(guided).to_have_attribute("src","/connexion/media/PORTAL-BIOMED-01.webm")
                verify_video_playback(guided,"atelier biomédical")
                for ident in ("US-PHANTOM-01","CT-VID-01","MRI-PHANTOM-01"):
                    native=direct.locator('#biomedical-library video[data-video-id="'+ident+'"]')
                    expect(native).to_be_visible()
                    verify_video_playback(native,ident)
                expect(direct.locator("#guided-video-retry")).to_be_hidden()
                direct.screenshot(path=str(output / "guided-video-playback.png"))
                direct.locator("#logout").click()
                expect(direct.locator("#password-form")).to_be_visible()
                # Exercise all nine private accounts through the actual login UI.
                for role, username in DEMO_USERNAMES.items():
                    direct.set_viewport_size({"width":1440,"height":900})
                    direct.locator("#demo-account-select").select_option(username)
                    expect(direct.locator("#username")).to_have_value(username)
                    expect(direct.locator("#password")).to_have_value("")
                    direct.locator("#password").fill(passwords[username])
                    direct.locator("#password-login").click()
                    expect(direct.locator("body")).to_have_attribute("data-role",role)
                    expect(direct.locator("#role-dashboard")).to_be_visible()
                    expect(direct.locator("#dashboard-views")).to_be_visible()
                    assert direct.locator("#role-kpis > article").count() >= 2
                    direct.screenshot(path=str(output / (role+"-desktop.png")))
                    direct.set_viewport_size({"width":390,"height":844})
                    assert direct.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                    direct.screenshot(path=str(output / (role+"-mobile.png")))
                    direct.locator("#nav-assistant").click()
                    chat=direct.locator("#maintenance-assistant")
                    expect(chat).to_be_visible()
                    chat.get_by_role("button",name="Mes indicateurs",exact=True).click()
                    expect(chat.locator(".maintenance-chat-log")).to_contain_text("Données de démonstration du périmètre autorisé")
                    # Browser speech text is distinct from the on-screen answer.
                    assert direct.evaluate("window.RCSSpeech.text('## Titre\\n**Important**\\n- Suite','fr-FR')") == "Titre. Important. Suite"
                    chat.get_by_role("button",name="Fermer",exact=True).click()
                    direct.locator("#logout").click()
                    expect(direct.locator("#password-form")).to_be_visible()
                browser.close()
            print("PASS: native Chromium form, tracking redirect, invalid key, style CSP, private login, cookie and anonymous API denial")
        finally:server.shutdown();t.join(timeout=3)
