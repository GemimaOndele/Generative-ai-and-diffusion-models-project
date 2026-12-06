"""Real Chromium browser recipe and visual evidence on synthetic loopback only."""
import json
import os
from pathlib import Path
import tempfile
import threading
import sys
from wsgiref.simple_server import make_server

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from playwright.sync_api import sync_playwright, expect
from rcs.access_policy import Role
from rcs.demo_api import make_app, make_credentials, QuietHandler, DEMO_PASSWORD, DEMO_USERNAMES
from rcs.demo_persistence import SQLiteDemoWorkflow
from rcs.multimodal_demo import run as build_lake

def run():
    output=Path("artifacts/rcs-platform-visual")
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as root:
        store=SQLiteDemoWorkflow(root)
        lake=Path(root)/"lake"
        build_lake(lake)
        csv_path=Path("data/raw/ai4i2020.csv")
        tokens, identities=make_credentials()
        with make_server("127.0.0.1",8765,make_app(identities,store,lake_dir=lake,ai4i_csv=csv_path if csv_path.is_file() else None,demo_password_login=True),handler_class=QuietHandler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(headless=True)
                    page=browser.new_page(viewport={"width":1440,"height":1000},device_scale_factor=1)
                    page.goto("http://127.0.0.1:8765/")
                    errors=[]
                    page.on("pageerror",lambda e: errors.append(type(e).__name__))
                    def login(role, label):
                        if page.locator("#logout").is_visible():
                            page.locator("#logout").click()
                        page.locator("#username").fill(DEMO_USERNAMES[role.value])
                        page.locator("#password").fill(DEMO_PASSWORD)
                        page.locator("#password-login").click()
                        expect(page.locator("#identity")).to_have_text(label)
                        expect(page.locator("#token")).to_have_value("")
                        expect(page.locator("#tasks")).not_to_be_empty()
                    def shot(name):
                        expect(page.locator("#token")).to_have_value("")
                        page.screenshot(path=str(output/(name+".png")),full_page=True,animations="disabled")
                    def advance(action,state):
                        page.get_by_role("button",name=action,exact=True).click()
                        expect(page.locator("#status")).to_contain_text("Action tracée : "+state)
                    expect(page.locator("#workspace")).to_be_hidden()
                    expect(page.locator("#session-panel")).to_be_visible()
                    expect(page.locator("#password-form")).to_be_visible()
                    page.locator("#username").fill("admin")
                    page.locator("#password").fill("bad-password")
                    page.locator("#password-login").click()
                    expect(page.locator("#status")).to_have_text("Session refusée")
                    login(Role.ADMIN,"Administrateur IT")
                    page.locator("#invite-role").select_option("operator")
                    page.locator("#create-invite").click()
                    expect(page.locator("#invite-code")).not_to_have_value("")
                    invitation=page.locator("#invite-code").input_value()
                    page.locator("#logout").click()
                    expect(page.locator("#workspace")).to_be_hidden()
                    page.locator("#registration summary").click()
                    page.locator("#invitation").fill(invitation)
                    page.locator("#register-username").fill("manip-demo")
                    page.locator("#register-password").fill("LocalTest2026!x")
                    page.locator("#register").click()
                    expect(page.locator("#registration-status")).to_contain_text("créé")
                    page.locator("#username").fill("manip-demo")
                    page.locator("#password").fill("LocalTest2026!x")
                    page.locator("#password-login").click()
                    expect(page.locator("#identity")).to_have_text("Manipulateur")
                    expect(page.locator("#account-panel")).to_be_hidden()
                    expect(page.locator("#data-panel")).to_be_hidden()
                    expect(page.locator("#new-credential")).to_have_value("")
                    shot("13_compte_invite")
                    login(Role.ADMIN,"Administrateur IT")
                    expect(page.locator("#registered-list article")).to_have_count(1)
                    page.locator("#registered-list button").click()
                    expect(page.locator("#registered-list article")).to_contain_text("Suspendu")
                    page.locator("#logout").click()
                    page.locator("#username").fill("manip-demo")
                    page.locator("#password").fill("LocalTest2026!x")
                    page.locator("#password-login").click()
                    expect(page.locator("#status")).to_have_text("Session refusée")
                    login(Role.ADMIN,"Administrateur IT")
                    page.locator("#registered-list button").click()
                    expect(page.locator("#registered-list article")).to_contain_text("Actif")
                    shot("14_administration_invites")
                    login(Role.OPERATOR,"Manipulateur")
                    expect(page.get_by_role("button",name="Signaler",exact=True)).to_be_visible()
                    expect(page.locator("#monitor")).to_be_disabled()
                    expect(page.locator("#multimodal")).to_be_disabled()
                    shot("01_operateur")
                    advance("Signaler","reported")
                    login(Role.TECHNICIAN,"Technicien biomédical")
                    expect(page.get_by_role("button",name="Qualifier",exact=True)).to_be_visible()
                    page.locator("#quality").click()
                    expect(page.locator("#result")).to_contain_text('"accepted": 1')
                    shot("02_technicien_qualite")
                    expect(page.get_by_role("heading",name="Inspection audiovisuelle — vidéo et son synchronisés")).to_be_visible()
                    if os.environ.get("RCS_AV_FILE"):
                        page.locator("#av-file").set_input_files(os.environ["RCS_AV_FILE"])
                        expect(page.locator("#av-player")).to_be_visible()
                        expect(page.locator("#av-player")).to_have_js_property("videoWidth",1280,timeout=15000)
                        expect(page.locator("#av-status")).to_contain_text("1280 × 720")
                    page.locator("#av-brand").fill("Marque à vérifier")
                    page.locator("#av-model").fill("ND")
                    page.locator("#av-clear").click()
                    expect(page.locator("#av-brand")).to_have_value("")
                    page.locator("#real-audio").click()
                    expect(page.locator("#audio-list audio")).to_have_count(2)
                    for player in page.locator("#audio-list audio").all():
                        expect(player).to_have_js_property("duration",10,timeout=15000)
                    shot("15_mimii_audio")
                    if csv_path.is_file():
                        page.locator("#ai4i").click()
                        expect(page.locator("#ai4i-metrics")).to_contain_text("339 labels de panne")
                        expect(page.locator("#ai4i-table tr")).to_have_count(13)
                        expect(page.locator("#ai4i-proof")).to_contain_text("dc6630cd9b1f0f853922fad78a1b6436570d3f1ec863f1dd5c4340ac56bc8a8e")
                        shot("12_ai4i_source")
                    else:
                        page.locator("#ai4i").click()
                        expect(page.locator("#ai4i-metrics")).to_contain_text("Gris")
                    page.locator("#multimodal").click()
                    expect(page.locator("#lake-status")).to_contain_text("Intégrité vérifiée")
                    expect(page.locator("#lake-metrics")).to_contain_text("Objets vérifiés : 4")
                    expect(page.locator("#lake-proof")).to_contain_text("source_sha256")
                    shot("08_multimodal")
                    gold=lake/"gold"/"summary.json"
                    original=gold.read_bytes()
                    try:
                        gold.write_bytes(b"tampered")
                        page.locator("#multimodal").click()
                        expect(page.locator("#lake-status")).to_contain_text("Gris")
                        expect(page.locator("#lake-metrics")).to_be_empty()
                        expect(page.locator("#lake-proof")).to_be_empty()
                        shot("09_multimodal_indisponible")
                    finally:
                        gold.write_bytes(original)
                    page.locator("#multimodal").click()
                    expect(page.locator("#lake-status")).to_contain_text("Intégrité vérifiée")
                    page.set_viewport_size({"width":390,"height":844})
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                    shot("10_multimodal_mobile")
                    page.set_viewport_size({"width":1440,"height":1000})
                    advance("Qualifier","qualified")
                    login(Role.MANAGER,"Responsable biomédical")
                    advance("Valider techniquement","technically_validated")
                    login(Role.TECHNICIAN,"Technicien biomédical")
                    advance("Enregistrer l'intervention","recorded")
                    expect(page.locator("#tasks")).to_contain_text("recorded")
                    shot("03_intervention")
                    login(Role.MANAGER,"Responsable biomédical")
                    advance("Approuver la proposition technique","technical_approved")
                    login(Role.FINANCE,"Finance")
                    expect(page.locator("#multimodal")).to_be_disabled()
                    expect(page.locator("#lake-metrics")).to_be_empty()
                    expect(page.locator("#lake-proof")).to_be_empty()
                    expect(page.get_by_role("button",name="Valider le budget",exact=True)).to_be_visible()
                    shot("04_finance")
                    advance("Valider le budget","financial_approved")
                    login(Role.PROCUREMENT,"Achats")
                    advance("Demander un devis","requested")
                    login(Role.SUPPLIER,"Fournisseur")
                    advance("Soumettre le devis","submitted")
                    login(Role.ADMIN,"Administrateur IT")
                    expect(page.locator("#account-list article")).to_have_count(9)
                    expect(page.locator("#session-metrics")).to_contain_text("Sessions actives : 1")
                    expect(page.get_by_role("button",name="Suspendre Administrateur IT")).to_be_disabled()
                    page.get_by_role("button",name="Suspendre Finance",exact=True).click()
                    expect(page.get_by_role("button",name="Réactiver Finance",exact=True)).to_be_visible()
                    shot("11_administration")
                    page.locator("#logout").click()
                    page.locator("#username").fill("finance")
                    page.locator("#password").fill(DEMO_PASSWORD)
                    page.locator("#password-login").click()
                    expect(page.locator("#status")).to_have_text("Session refusée")
                    expect(page.locator("#account-panel")).to_be_hidden()
                    login(Role.ADMIN,"Administrateur IT")
                    page.get_by_role("button",name="Réactiver Finance",exact=True).click()
                    expect(page.get_by_role("button",name="Suspendre Finance",exact=True)).to_be_visible()
                    login(Role.FINANCE,"Finance")
                    expect(page.locator("#account-panel")).to_be_hidden()
                    login(Role.ADMIN,"Administrateur IT")
                    page.locator("#monitor").click()
                    expect(page.locator("#metrics")).to_contain_text("P95 API")
                    shot("05_monitoring")
                    moved=store.path.with_suffix(".offline")
                    store.path.rename(moved)
                    try:
                        for _ in range(3):
                            with page.expect_response(lambda r:r.url.endswith("/readyz") and r.status==503):
                                page.locator("#probe").click()
                        expect(page.locator("#metrics")).to_contain_text("ACTIVE")
                        shot("06_alerte")
                    finally:
                        moved.rename(store.path)
                    with page.expect_response(lambda r:r.url.endswith("/readyz") and r.status==200):
                        page.locator("#probe").click()
                    expect(page.locator("#metrics")).to_contain_text("Aucune")
                    expect(page.locator("#traces")).to_contain_text("RESOLVED")
                    shot("07_reprise")
                    page.locator("#logout").click()
                    expect(page.locator("#traces")).to_be_empty()
                    expect(page.locator("#monitor")).to_be_disabled()
                    assert not errors, "browser errors"
                    assert store.event_count()==8
                    browser.close()
                report={"scope":"synthetic_local_browser_recipe","result":"PASS","screenshots":sorted(p.name for p in output.glob("*.png")),"workflow_events":8,"server_sessions":True,"password_login":True,"mimii_audio_verified":True,"av_review_form":True,"av_candidate_loaded":bool(os.environ.get("RCS_AV_FILE")),"invitation_registration":True,"role_navigation":True,"ai4i_csv_verified":csv_path.is_file(),"multimodal_objects":4,"server_account_suspension":True,"multimodal_corruption_refused":True,"multimodal_mobile_no_horizontal_overflow":True,"browser":"Chromium","limitations":"Automated browser recipe, not independent human UX validation; no LLM, no medical system."}
                (output/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
                print(json.dumps(report))
            finally:
                server.shutdown()
                thread.join(timeout=5)

if __name__=="__main__":
    run()
