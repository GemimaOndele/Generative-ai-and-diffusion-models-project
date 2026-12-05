import asyncio,json,os
from pathlib import Path
from playwright.async_api import async_playwright
async def main():
    out=Path("evidence-pages");out.mkdir(exist_ok=True)
    async with async_playwright() as p:
        browser=await p.chromium.launch()
        page=await browser.new_page(viewport={"width":1440,"height":960})
        errors=[];external=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.on("request",lambda r: external.append(r.url) if not r.url.startswith("http://127.0.0.1:8000/") else None)
        await page.goto("http://127.0.0.1:8000/platform/")
        await page.get_by_role("heading",name="Vue d’ensemble",exact=True).wait_for()
        async def view(role,module):
            await page.locator("#role").select_option(role)
            await page.locator("[data-module='"+module+"']").click()
        async def shot(name):
            await page.screenshot(path=str(out/(name+".png")),full_page=True)
        await shot("01_overview")
        await view("biomedical_manager","fleet")
        await page.get_by_text("Gris — données insuffisantes",exact=True).last.wait_for()
        await shot("02_fleet")
        await view("biomedical_technician","signals")
        await page.get_by_role("button",name="Lire le flux fictif").click()
        await page.get_by_text("Scénario T4",exact=True).wait_for(timeout=10000)
        await page.get_by_role("button",name="Mettre en pause le flux fictif").click()
        await page.get_by_role("img",name="Série d’indices synthétiques").wait_for()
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
        await shot("07_models")
        await view("it_admin","monitor")
        await shot("08_monitoring")
        await view("finance","cost")
        await shot("09_finops")
        await view("it_admin","admin")
        await shot("10_admin")
        await page.set_viewport_size({"width":390,"height":844})
        await view("biomedical_manager","overview")
        assert await page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), await page.evaluate("({width:window.innerWidth,scroll:document.documentElement.scrollWidth})")
        for module in ["fleet","signals","alerts","purchase","assistant","models","monitor","cost"]:
            await view("biomedical_manager",module)
            assert await page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), module
        await view("biomedical_manager","overview")
        await shot("11_mobile")
        assert not errors,errors
        assert not external,external
        await browser.close()
    report={"scope":"public_static_synthetic_prototype","result":"PASS","screenshots":11,"workflow_transitions":8,"browser_errors":0,"external_requests":0,"limitations":"No real authentication, model inference, clinical telemetry or purchases"}
    (out/"report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
asyncio.run(main())
