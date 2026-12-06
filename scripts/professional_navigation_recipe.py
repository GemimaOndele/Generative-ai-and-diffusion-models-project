"""Navigation regression recipe: real Chromium, synthetic local accounts only."""
import json, os, tempfile, threading
from pathlib import Path
from wsgiref.simple_server import make_server, WSGIServer
from socketserver import ThreadingMixIn
class Server(ThreadingMixIn, WSGIServer):
    daemon_threads=True
from playwright.sync_api import sync_playwright, expect
from rcs.demo_api import make_app, make_credentials, QuietHandler, DEMO_PASSWORD

out=Path('artifacts/professional-navigation');out.mkdir(parents=True,exist_ok=True)
_,identities=make_credentials()
with make_server('127.0.0.1',8765,make_app(identities,demo_password_login=True),handler_class=QuietHandler,server_class=Server) as server:
    worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.environ.get('RCS_CHROMIUM_PATH') or None)
            page=browser.new_page(viewport={'width':1440,'height':1000});errors=[]
            page.on('pageerror',lambda e: errors.append(str(e)))
            print('browser started',flush=True)
            page.goto('http://127.0.0.1:8765/')
            print('login loaded',flush=True)
            page.locator('#username').fill('admin');page.locator('#password').fill(DEMO_PASSWORD);page.locator('#password-login').click()
            print('login submitted',flush=True)
            expect(page.locator('#role-dashboard')).to_be_visible();expect(page.locator('#business-panel')).to_be_hidden()
            page.locator('#nav-admin').click();expect(page.locator('#account-panel')).to_be_visible();expect(page.locator('#role-dashboard')).to_be_hidden()
            page.locator('#nav-back').click();expect(page.locator('#role-dashboard')).to_be_visible()
            page.screenshot(path=str(out/'admin-desktop.png'),full_page=True)
            page.locator('#nav-assistant').click();expect(page.locator('#maintenance-assistant')).to_be_visible()
            page.locator('#maintenance-assistant').get_by_role('button',name='Fermer',exact=True).click();expect(page.locator('#maintenance-assistant')).to_be_hidden()
            page.locator('.assistant-launcher').click();expect(page.locator('#maintenance-assistant')).to_be_visible()
            page.locator('#logout').click();expect(page.locator('#workspace')).to_be_hidden();expect(page.locator('.assistant-launcher')).to_have_count(0)
            page.set_viewport_size({'width':390,'height':844})
            page.locator('#username').fill('finance');page.locator('#password').fill(DEMO_PASSWORD);page.locator('#password-login').click()
            expect(page.locator('#role-dashboard')).to_be_visible();expect(page.locator('#nav-admin')).to_be_hidden();expect(page.locator('#nav-assistant')).to_be_hidden()
            page.get_by_role('link',name='Dossiers & interventions').click();expect(page.locator('#business-panel')).to_be_visible();expect(page.locator('#role-dashboard')).to_be_hidden()
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            page.screenshot(path=str(out/'finance-mobile.png'),full_page=True)
            assert not errors,errors
            (out/'result.json').write_text(json.dumps({'status':'PASS','scope':'synthetic local Chromium','desktop':[1440,1000],'mobile':[390,844],'page_errors':errors,'checks':['single module','back navigation','admin accounts access','floating rules assistant','logout cleanup','finance denied admin and assistant','no mobile horizontal overflow']},indent=2),encoding='utf-8')
            browser.close()
    finally:server.shutdown()

