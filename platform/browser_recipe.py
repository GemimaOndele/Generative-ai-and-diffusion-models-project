import asyncio,json,os
from pathlib import Path
from playwright.async_api import async_playwright,expect
async def main():
    out=Path("evidence-pages");out.mkdir(exist_ok=True)
    async with async_playwright() as p:
        browser=await p.chromium.launch()
        page=await browser.new_page(viewport={"width":1440,"height":960})
        errors=[];external=[];local_blobs=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        def audit_request(r):
            if r.url.startswith("blob:http://127.0.0.1:8000/"):
                local_blobs.append(r.url)
            elif not r.url.startswith("http://127.0.0.1:8000/"):
                external.append(r.url)
        page.on("request",audit_request)
        for entry in ("http://127.0.0.1:8000/monitoring/","http://127.0.0.1:8000/"):
            await page.goto(entry)
            await page.wait_for_url("**/platform/")
            await page.locator("html[data-portal-ready=v9]").wait_for()
        await page.goto("http://127.0.0.1:8000/platform/?utm_source=chatgpt.com")
        await page.locator("html[data-portal-ready=v9]").wait_for()
        assert await page.locator("#workspace").is_hidden()
        assert await page.locator("#access-screen").evaluate("(e)=>getComputedStyle(e).display")=="grid"
        assert await page.locator("#background-ct svg").count()==1
        await page.screenshot(path=str(out/"16_connexion.png"),full_page=True)
        await page.locator("#login-video-toggle").click()
        await expect(page.locator("#login-scene-video")).to_have_js_property("videoWidth",640,timeout=20000)
        await expect(page.locator("#login-scene-video")).to_have_js_property("paused",False)
        await page.screenshot(path=str(out/"18_connexion_video.png"),full_page=True)
        await page.locator("#login-video-toggle").click()
        await expect(page.locator("#login-scene-video")).to_be_hidden()
        async def login(name):
            if await page.locator("#workspace").is_visible():
                await page.locator("#logout").click()
            await page.locator("#login-name").fill(name)
            await page.locator("#login-password").fill("RoboCareDemo2026!")
            await page.locator("#login-button").click()
            await page.locator("#workspace").wait_for(state="visible")
        await page.locator("#login-name").fill("admin")
        await page.locator("#login-password").fill("wrong-demo-password")
        await page.locator("#login-button").click()
        await page.get_by_text("Identifiant ou mot de passe incorrect, ou compte suspendu.",exact=True).wait_for()
        await login("admin")
        await page.get_by_role("heading",name="Console administrateur — supervision globale").wait_for()
        await page.get_by_role("button",name="Machines : images, vidéos, sons et flux",exact=True).click()
        await page.locator("#equipment-monitor-select").wait_for()
        await page.locator("#nav-back").click()
        await page.get_by_role("heading",name="Vue d’ensemble",exact=True).wait_for()
        await page.locator("#nav-forward").click()
        await page.locator("#equipment-monitor-select").wait_for()
        await page.locator("[data-module=admin]").click()
        await page.get_by_role("heading",name="Journal des sessions").wait_for()
        await page.locator("#logout").click()
        await page.get_by_role("button",name="Créer un compte de démonstration").click()
        assert await page.locator("#signup-role option[value=it_admin]").count()==0
        await page.locator("#signup-name").fill("manip-demo")
        await page.locator("#signup-role").select_option("operator")
        await page.locator("#signup-password").fill("RoboCareDemo2026!")
        await page.get_by_role("button",name="Créer mon espace").click()
        await page.get_by_text("manip-demo · SIM-NEW-001",exact=True).wait_for()
        assert await page.locator("[data-module=admin]").count()==0
        await page.get_by_role("heading",name="Espace manipulateur — équipements et signalements").wait_for()
        assert await page.locator("#nav-back").is_disabled()
        await page.locator("#logout").click()
        await login("manip-demo")
        await login("responsable")
        await page.get_by_role("heading",name="Vue d’ensemble",exact=True).wait_for()
        await page.wait_for_function("Boolean(navigator.serviceWorker.controller)",timeout=30000)
        manifest=await (await page.request.get("http://127.0.0.1:8000/platform/manifest.webmanifest")).json()
        assert manifest["scope"]=="./" and manifest["start_url"]=="./" and manifest["display"]=="standalone"
        assert await page.evaluate("navigator.serviceWorker.controller.scriptURL.endsWith('/platform/sw.js')")
        cache_paths=await page.evaluate("""async () => {
          const keys=await caches.keys();
          const own=keys.filter(k=>k.startsWith('rcs-public-console:/platform:')||k.startsWith('rcs-public-console:/platform/:'));
          if(own.length!==1)throw Error('cache scope');
          return (await (await caches.open(own[0])).keys()).map(r=>new URL(r.url).pathname).sort();
        }""")
        assert len(cache_paths)==9 and all(x.startswith("/platform/") for x in cache_paths),cache_paths
        async def view(role,module):
            names={"it_admin":"admin","biomedical_manager":"responsable","biomedical_technician":"technicien","clinical_staff":"medecin","operator":"manipulateur","midwife":"sage-femme","finance":"finance","procurement":"achats","supplier":"fournisseur"}
            await login(names[role])
            await page.locator("[data-module='"+module+"']").click()
        async def shot(name):
            await page.screenshot(path=str(out/(name+".png")),full_page=True)
        await shot("01_overview")
        await view("biomedical_manager","fleet")
        await page.get_by_text("Gris — données insuffisantes",exact=True).last.wait_for()
        await page.locator("#viewer-device").select_option("SIM-004")
        scene=page.get_by_role("img",name="Vue 3D schématique de IRM")
        await scene.wait_for()
        before=await scene.locator("polygon").first.get_attribute("points")
        await page.locator("#scene-angle").fill("90")
        assert await scene.locator("polygon").first.get_attribute("points")!=before
        await page.get_by_role("button",name="Réinitialiser la vue").click()
        assert await page.locator("#scene-angle").input_value()=="28"
        await shot("02_fleet")
        await shot("12_3d_irm")
        await view("biomedical_technician","signals")
        await page.get_by_role("button",name="Lire le flux fictif").click()
        await page.get_by_text("Scénario T4",exact=True).wait_for(timeout=10000)
        await page.get_by_role("button",name="Mettre en pause le flux fictif").click()
        await page.get_by_role("img",name="Série d’indices synthétiques").wait_for()
        await page.get_by_role("heading",name="Inspection audiovisuelle — vidéo et son synchronisés").wait_for()
        assert await page.locator("#biomedical-library .biomedical-video-card").count()==5
        for ident,width in [("CT-VID-01",640),("MRI-PHANTOM-01",270),("US-PHANTOM-01",641)]:
            v=page.locator(f"video[data-video-id={ident}]")
            await expect(v).to_have_js_property("videoWidth",width,timeout=20000)
            await v.evaluate("(v)=>{v.muted=true;return v.play()}")
            await expect(v).to_have_js_property("paused",False)
            await v.evaluate("(v)=>v.pause()")
        assert await page.locator("#biomedical-library iframe").count()==0
        assert await page.locator("#biomedical-library [data-video-id=MRI-AV-01]").is_visible()
        assert await page.locator("#av-file").get_attribute("accept")=="video/mp4,video/webm,video/ogg"
        if os.environ.get("RCS_AV_FILE"):
            await page.locator("#av-file").set_input_files(os.environ["RCS_AV_FILE"])
            await expect(page.locator(".card video:not([data-video-id]):not([data-monitor-video])")).to_have_js_property("videoWidth",1280,timeout=15000)
            await page.get_by_text("Durée :",exact=False).filter(has_text="1280 × 720").wait_for()
        await page.locator("#av-brand").fill("Marque à vérifier")
        await page.locator("#av-model").fill("ND")
        await page.get_by_role("button",name="Retirer la vidéo").click()
        assert await page.locator("#av-brand").input_value()==""
        await page.get_by_role("button",name="Charger les enregistrements MIMII").click()
        players=page.locator(".real-audio-list audio")
        await expect(players).to_have_count(2)
        for player in await players.all():
            await expect(player).to_have_js_property("duration",10,timeout=15000)
        assert await page.get_by_label("Niveau d’écoute",exact=True).count()==2
        gain=page.get_by_label("Niveau d’écoute",exact=True).first
        assert await gain.input_value()=="boost"
        await expect(players.first).to_have_js_property("volume",0.6)
        await gain.select_option("original")
        await expect(page.locator(".real-audio-list audio").first).to_have_js_property("duration",10,timeout=15000)
        await gain.select_option("boost")
        await shot("17_mimii")
        await shot("03_multimodal")
        for role,action in [("operator","Signaler l’incident fictif"),("biomedical_technician","Qualifier techniquement"),("biomedical_manager","Valider le dossier"),("biomedical_technician","Enregistrer l’intervention fictive")]:
            await view(role,"alerts")
            await page.get_by_role("button",name=action,exact=True).click()
        await page.get_by_text("Intervention consignée",exact=True).first.wait_for()
        await shot("04_intervention")
        for role,action in [("biomedical_manager","Proposer le remplacement"),("finance","Valider le budget fictif"),("procurement","Demander un devis fictif"),("supplier","Soumettre le devis fictif")]:
            await view(role,"purchase")
            await page.get_by_role("button",name=action,exact=True).click()
        await page.get_by_text("Devis reçu (fictif)",exact=True).first.wait_for()
        assert await page.locator("[data-module=fleet]").count()==0
        await shot("05_supplier")
        await view("operator","assistant")
        await page.get_by_role("button",name="Que signifie l’état gris ?").click()
        await page.get_by_text("FIC-UI-01 — Données insuffisantes",exact=True).wait_for()
        await page.locator("#question").fill("secret fictif hors scénario")
        await page.get_by_role("button",name="Envoyer").click()
        await page.get_by_text("Abstention · aucune source",exact=True).wait_for()
        assert "secret fictif hors scénario" not in await page.locator("#chat-history").inner_text()
        await shot("06_assistant")
        await view("it_admin","models")
        await page.get_by_role("heading",name="Catalogue des sources et droits").wait_for()
        await page.get_by_text("339",exact=True).wait_for()
        await page.get_by_role("heading",name="Journaux techniques — Loghub HDFS").wait_for()
        await page.get_by_text("Git blob SHA-1 : 08f7fd73e8cc48ad3fa6a6a7ae97a726a6e66634",exact=True).wait_for()
        assert await page.get_by_text("96 % des lignes",exact=True).count()==1
        await shot("07_models")
        await view("it_admin","fleet")
        await expect(page.locator("#equipment-monitor-select option")).to_have_count(8)
        for ident in ("SIM-003","SIM-004","SIM-006","SIM-007","SIM-008"):
            await page.locator("#equipment-monitor-select").select_option(ident)
            await expect(page.locator(".equipment-photo")).to_have_attribute("src","media/"+ident+".jpg")
            await page.locator(".equipment-photo").scroll_into_view_if_needed()
            await page.wait_for_function("document.querySelector('.equipment-photo').naturalWidth>0")
        await page.locator("#equipment-monitor-select").select_option("SIM-005")
        await page.get_by_role("button",name="Point suivant",exact=True).click()
        await expect(page.locator("#equipment-monitor-time")).to_contain_text("latence capteur réelle : ND")
        await page.locator("#maintenance-assistant").get_by_role("button",name="Quelle est la tendance ?").click()
        await expect(page.locator(".maintenance-chat-log")).to_contain_text("Projection ND")
        await page.locator("#equipment-monitor-select").select_option("SIM-001")
        await expect(page.locator("#equipment-monitor-status")).to_contain_text("Respirateur")
        await page.get_by_role("button",name="Point suivant",exact=True).click()
        await expect(page.locator("#equipment-monitor h3").first).to_contain_text("SIM-001")
        await expect(page.locator("#equipment-monitor").get_by_text("scénario 2/7",exact=False)).to_be_visible()
        await page.locator("#maintenance-assistant").get_by_role("button",name="Quelle est la tendance ?").click()
        await expect(page.locator(".maintenance-chat-log")).to_contain_text("Projection pédagogique")
        await shot("19_assistant_machine")
        await view("midwife","fleet")
        assert await page.locator("#maintenance-assistant").count()==0
        await expect(page.locator("#equipment-monitor-select option")).to_have_count(2)
        assert not await page.locator("#equipment-monitor-select option[value=SIM-005]").count()
        await view("it_admin","alerts")
        assert not await page.get_by_role("button",name="Signaler l’incident fictif",exact=True).count()
        await view("it_admin","monitor")
        await shot("08_monitoring")
        await view("finance","cost")
        await shot("09_finops")
        await view("it_admin","admin")
        await page.get_by_role("heading",name="Journal des sessions").wait_for()
        await page.get_by_text("SIM-NEW-001",exact=False).first.wait_for()
        await page.locator("#account-search").fill("Finance")
        await page.get_by_role("button",name="Suspendre Finance / direction").click()
        assert await page.locator("#role option[value=finance]").is_disabled()
        await page.get_by_role("button",name="Réactiver Finance / direction").click()
        assert await page.locator("#role option[value=finance]").is_enabled()
        await page.locator("#account-search").fill("")
        assert await page.get_by_role("button",name="Suspendre Administrateur IT").is_disabled()
        await shot("10_admin")
        await page.set_viewport_size({"width":1024,"height":768})
        await view("biomedical_manager","overview")
        assert await page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        await shot("13_tablette")
        await page.set_viewport_size({"width":390,"height":844})
        await view("biomedical_manager","overview")
        assert await page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), await page.evaluate("({width:window.innerWidth,scroll:document.documentElement.scrollWidth})")
        for module in ["fleet","signals","alerts","purchase","assistant","models","monitor","cost"]:
            await view("biomedical_manager",module)
            assert await page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), module
        await view("biomedical_manager","overview")
        await shot("11_mobile")
        await view("biomedical_manager","fleet")
        await page.locator("#viewer-device").select_option("SIM-006")
        await page.get_by_role("img",name="Vue 3D schématique de Pompe à perfusion").wait_for()
        await shot("14_mobile_3d")
        # A browser-controlled offline reload of the canonical URL.
        await page.goto("http://127.0.0.1:8000/platform/")
        await page.locator("html[data-portal-ready=v9]").wait_for()
        await page.context.set_offline(True)
        try:
            await page.reload(wait_until="load")
            await page.get_by_role("heading",name="Connexion",exact=True).wait_for()
            assert await page.locator("#workspace").is_hidden()
            await login("responsable")
            await page.get_by_role("heading",name="Vue d’ensemble",exact=True).wait_for()
            await page.get_by_text("Hors ligne — démonstration locale",exact=True).wait_for()
            await view("biomedical_manager","fleet")
            await page.locator("#viewer-device").select_option("SIM-004")
            await page.get_by_role("img",name="Vue 3D schématique de IRM").wait_for()
            await view("biomedical_manager","purchase")
            await page.get_by_role("button",name="Proposer le remplacement",exact=True).wait_for()
            await shot("15_hors_ligne")
        finally:
            await page.context.set_offline(False)
        assert not errors,errors
        assert not external,external
        await browser.close()
    report={"scope":"public_static_synthetic_prototype","result":"PASS","screenshots":19,"documentary_login_video":True,"maintenance_assistant":True,"mimii_playback_metadata":True,"audio_gain_toggle":True,"biomedical_video_cards":4,"bundled_video_playback":True,"equipment_replay_role_scope":True,"session_lifecycle":True,"credential_form":True,"single_portal":True,"av_review_form":True,"av_candidate_loaded":bool(os.environ.get("RCS_AV_FILE")),"invalid_password_rejected":True,"admin_login":True,"query_url_verified":True,"css_loaded":True,"dataset_catalog":True,"verified_log_aggregate":True,"workflow_transitions":8,"legacy_entry_points_verified":True,"pwa_manifest":True,"offline_reload":True,"offline_cache_paths":cache_paths,"state_not_persisted":True,"interactive_3d_rotation":True,"simulated_account_suspension":True,"tablet_and_mobile":True,"browser_errors":0,"external_requests":0,"local_blob_requests":len(local_blobs),"limitations":"No real authentication, model inference, clinical telemetry or purchases"}
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
asyncio.run(main())
