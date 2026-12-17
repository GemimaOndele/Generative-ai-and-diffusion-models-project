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
# Controlled Web Speech callbacks; this does NOT test microphone hardware or sound quality.
SPEECH_FIXTURE = """
(() => {
 const state={recognizer:null,utterance:null,starts:0,spoken:[],cancels:0};
 const synth=new EventTarget();
 Object.assign(synth,{speaking:false,pending:false,paused:false,
 getVoices:()=>["fr-FR","en-US"].map(lang=>({lang,name:"Test "+lang,voiceURI:lang,localService:true})),
 speak(u){state.utterance=u;state.spoken.push({text:u.text,lang:u.lang});this.speaking=true;u.onstart?.();},
 cancel(){state.cancels++;this.speaking=false;this.pending=false;const old=state.utterance;state.utterance=null;old?.onerror?.({error:"canceled"});},
 resume(){this.paused=false;}});
 class Recognition {
  static async available(){return "available";}
  start(){state.recognizer=this;state.starts++;}
  stop(){state.recognizer=null;this.onend?.();}
  abort(){state.recognizer=null;this.onend?.();}
 }
 Recognition.prototype.processLocally=false;
 Object.defineProperty(window,"SpeechRecognition",{value:Recognition,configurable:true});
 Object.defineProperty(window,"speechSynthesis",{value:synth,configurable:true});
 Object.defineProperty(window,"SpeechSynthesisUtterance",{value:class {constructor(text){this.text=text;}},configurable:true});
 window.__rcsSpeechTest={state,synth,
 say(text){if(!state.recognizer)throw Error("not listening");const row=[{transcript:text}];row.isFinal=true;state.recognizer.onresult({results:[row]});},
 finish(){const u=state.utterance;if(!u)throw Error("not speaking");state.utterance=null;synth.speaking=false;u.onend?.();}};
})();
"""
def wait_speech(page, expr, seconds=8):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        if page.evaluate(expr):return
        time.sleep(.1)
    raise AssertionError("speech fixture timeout: "+expr)

def verify_chat_speech(page,chat):
    box=chat.locator("textarea")
    log=chat.locator(".maintenance-chat-log")
    voice=chat.locator(".assistant-conversation")
    record=chat.locator(".assistant-dictation")
    # Real server tool response, synthetic fixture feedback only.
    expect(log).to_contain_text("Données de démonstration du périmètre autorisé")
    chat.get_by_role("button",name="👍 Utile",exact=True).last.click()
    expect(log).to_contain_text("Avis enregistré pour évaluation")
    chat.get_by_role("button",name="Lire la réponse",exact=True).click()
    wait_speech(page,"!!window.__rcsSpeechTest.state.utterance")
    chat.get_by_role("button",name="Interrompre la lecture",exact=True).click()
    assert page.evaluate("!window.__rcsSpeechTest.synth.speaking")
    # Dictation preserves the text until the user sends it.
    record.click()
    wait_speech(page,"!!window.__rcsSpeechTest.state.recognizer")
    page.evaluate("window.__rcsSpeechTest.say('Bonjour')")
    record.click()
    expect(box).to_have_value("Bonjour")
    chat.get_by_role("button",name="Envoyer",exact=True).click()
    expect(log).to_contain_text("Bonjour ! Je suis RoboCare AI.")
    # Three alternating turns, no microphone active during synthesis.
    chat.locator(".assistant-voice-settings summary").click()
    chat.get_by_label("Pause avant réponse automatique").select_option("manual")
    voice.click()
    for _ in range(3):
        wait_speech(page,"!!window.__rcsSpeechTest.state.recognizer")
        page.evaluate("window.__rcsSpeechTest.say('Bonjour')")
        chat.get_by_role("button",name="Terminer le tour",exact=True).click()
        wait_speech(page,"!!window.__rcsSpeechTest.state.utterance")
        assert page.evaluate("window.__rcsSpeechTest.state.recognizer===null")
        expect(chat.get_by_label("Mesures du dernier tour vocal")).to_contain_text("envoi → début lecture :")
        assert "non mesuré" not in chat.get_by_label("Mesures du dernier tour vocal").inner_text()
        page.evaluate("window.__rcsSpeechTest.finish()")
    wait_speech(page,"!!window.__rcsSpeechTest.state.recognizer")
    # Controlled transport fixture: verify that real UI logic starts speech
    # before the final response, then reads only the unseen suffix.
    gate={"final":False}
    chat_pattern="**/api/assistant/chat"
    job_pattern="**/api/assistant/jobs/*"
    def submit_fixture(route):
        route.fulfill(json={"llm_status":"pending","job_id":"voice-stream-fixture"})
    def poll_fixture(route):
        if gate["final"]:
            route.fulfill(json={"llm_status":"generated","llm_model":"test fixture","text":"Voici une première phrase complète. Voici la suite.","answer_complete":True})
        else:
            route.fulfill(json={"llm_status":"pending","job_id":"voice-stream-fixture","partial_text":"Voici une première phrase complète. Voici"})
    page.route(chat_pattern,submit_fixture)
    page.route(job_pattern,poll_fixture)
    try:
        page.evaluate("window.__rcsSpeechTest.say('Explique la maintenance préventive')")
        chat.get_by_role("button",name="Terminer le tour",exact=True).click()
        wait_speech(page,"!!window.__rcsSpeechTest.state.utterance")
        assert "première phrase" in page.evaluate("window.__rcsSpeechTest.state.utterance.text")
        assert "suite" not in page.evaluate("window.__rcsSpeechTest.state.utterance.text")
        assert page.evaluate("window.__rcsSpeechTest.state.recognizer===null")
        assert not gate["final"]
        page.evaluate("window.__rcsSpeechTest.finish()")
        gate["final"]=True
        wait_speech(page,"!!window.__rcsSpeechTest.state.utterance")
        assert "suite" in page.evaluate("window.__rcsSpeechTest.state.utterance.text")
        assert "première phrase" not in page.evaluate("window.__rcsSpeechTest.state.utterance.text")
        page.evaluate("window.__rcsSpeechTest.finish()")
        wait_speech(page,"!!window.__rcsSpeechTest.state.recognizer")
        print("PASS voice: early sentence, unseen suffix, browser onset metrics; transport fixture only")
    finally:
        page.unroute(chat_pattern,submit_fixture)
        page.unroute(job_pattern,poll_fixture)
    voice.click()
    assert page.evaluate("window.__rcsSpeechTest.state.recognizer===null")
    chat.get_by_label("Langue de RoboCare AI").select_option("en-US")
    box.fill("Hello")
    chat.get_by_role("button",name="Envoyer",exact=True).click()
    expect(log).to_contain_text("Hello! I am RoboCare AI.")
    chat.get_by_role("button",name="Lire la réponse",exact=True).click()
    wait_speech(page,"!!window.__rcsSpeechTest.state.utterance")
    assert page.evaluate("window.__rcsSpeechTest.state.utterance.lang")== "en-US"
    page.evaluate("window.__rcsSpeechTest.finish()")
    chat.get_by_label("Langue de RoboCare AI").select_option("fr-FR")
    # Shortcut during dictation must stop the microphone.
    record.click()
    wait_speech(page,"!!window.__rcsSpeechTest.state.recognizer")
    chat.get_by_role("button",name="Mes indicateurs",exact=True).click()
    expect(chat.get_by_role("button",name="Envoyer",exact=True)).to_be_enabled()
    assert page.evaluate("window.__rcsSpeechTest.state.recognizer===null")
    # Reproduce the user's transcribed question through the real API, without a model.
    box.fill("peux-tu par exemple me donner le quel est l'état de la machine")
    chat.get_by_role("button",name="Envoyer",exact=True).click()
    expect(log).to_contain_text("De quelle machine")
    # Local-only attachment UI: selection, removal, no automatic model analysis.
    chat.locator('input[type="file"]').set_input_files({"name":"note.txt","mimeType":"text/plain","buffer":b"Fixture text"})
    expect(chat).to_contain_text("note.txt")
    expect(chat).to_contain_text("Aucun contenu visuel analysé")
    chat.get_by_role("button",name="Retirer note.txt",exact=True).click()
    expect(chat.get_by_role("button",name="Retirer note.txt",exact=True)).to_have_count(0)
    chat.get_by_role("button",name="Mode appel dynamique",exact=True).click()
    expect(chat.get_by_label("Vitesse de lecture")).to_have_value("1.25")
    expect(chat.get_by_label("Pause avant réponse automatique")).to_have_value("1200")
    chat.get_by_role("button",name="Écouter la voix",exact=True).click()
    wait_speech(page,"!!window.__rcsSpeechTest.state.utterance")
    assert page.evaluate("window.__rcsSpeechTest.state.utterance.rate")==1.25
    page.evaluate("window.__rcsSpeechTest.finish()")
    chat.get_by_role("button",name="Tester le microphone",exact=True).click()
    expect(chat.get_by_label("Diagnostic microphone local")).to_contain_text("Diagnostic terminé",timeout=12000)
    expect(chat.get_by_label("Diagnostic microphone local")).to_contain_text("dBFS")
    expect(chat.get_by_role("button",name="Tester le microphone",exact=True)).to_be_enabled()
    print("PASS voice: local Web Audio input diagnostic with virtual microphone, no physical acoustic claim")
    chat.get_by_role("button",name="Caméra",exact=True).click()
    expect(chat.get_by_role("button",name="Prendre et scanner",exact=True)).to_be_enabled(timeout=15000)
    chat.get_by_role("button",name="Prendre et scanner",exact=True).click()
    expect(log).to_contain_text("Analyse locale :",timeout=15000)
    expect(chat.locator(".assistant-camera-panel")).to_be_hidden()
    assert page.locator(".assistant-camera-panel video").evaluate("(v)=>v.srcObject===null")
    print("PASS chatbot: synthetic Web Speech dictation, reading, interruption, three turns, EN, tool and feedback; natural machine status; local attachment selection/removal; fake camera capture and local pixel scan; dynamic voice settings")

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
                browser=pw.chromium.launch(executable_path=os.environ.get('RCS_CHROMIUM_PATH') or None,args=["--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
                page=browser.new_page(ignore_https_errors=True)
                page.goto(url+"/?utm_source=chatgpt.com")
                assert page.url==url+"/"
                expect(page.locator("#key")).to_have_count(0)
                expect(page.locator("#public-home")).to_be_visible(timeout=15000)
                expect(page.locator("#open-login")).to_have_text("Se connecter")
                page.locator("#open-login").click()
                expect(page.locator("#password-form")).to_be_visible()
                assert not observed
                assert page.request.get(url+"/api/accounts").status==401
                # Legacy access remains testable without exposing a key field on the home page.
                def submit_key(value):
                    return page.request.post(url+"/preview/access",form={"key":value},
                                             headers={"Origin":url},max_redirects=0)
                denied=submit_key("incorrect")
                assert denied.status==403 and "Clé non reconnue" in denied.text()
                assert page.request.get(url+"/api/accounts").status==401
                assert submit_key(key).status==303
                assert observed==["https://"+HOST,"https://"+HOST],observed
                cookie=next(c for c in page.context.cookies() if c["name"]=="rcs_preview_gate")
                assert cookie["secure"] and cookie["httpOnly"] and cookie["sameSite"]=="Strict"
                assert page.request.get(url+"/api/accounts").status==401
                direct = browser.new_page(ignore_https_errors=True)
                direct.add_init_script(SPEECH_FIXTURE)
                direct.goto(url + "/connexion")
                expect(direct.locator("#password-form")).to_be_visible(timeout=15000)
                expect(direct.locator("#key")).to_have_count(0)
                # Single sign-in form: no public profile list, no video background.
                expect(direct.locator("#demo-account-select")).to_have_count(0)
                expect(direct.locator("#login-scene-video")).to_have_count(0)
                direct.locator("#email-show-signup").click()
                expect(direct.locator("#password-form")).to_be_hidden()
                direct.locator("#auth-show-login").click()
                expect(direct.locator("#password-form")).to_be_visible()
                manifest = direct.request.get(url + "/connexion/manifest.webmanifest")
                assert manifest.ok and manifest.json()["start_url"] == "/"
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
                direct.locator("#dashboard-views").get_by_role("button",name="Tous les indicateurs").click()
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
                    # Alternate username and reserved demo e-mail; the server decides the role.
                    direct.locator("#username").fill(username if list(DEMO_USERNAMES.values()).index(username) % 2 else username + "@demo.robocare.test")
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
                    if username=="admin":
                        verify_chat_speech(direct,chat)
                    chat.get_by_role("button",name="Fermer",exact=True).click()
                    direct.locator("#logout").click()
                    expect(direct.locator("#password-form")).to_be_visible()
                browser.close()
            print("PASS: public home, tracking redirect, legacy key checks, private login, cookie and anonymous API denial")
        finally:server.shutdown();t.join(timeout=3)
