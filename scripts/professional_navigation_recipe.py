"""Navigation regression recipe: real Chromium, synthetic local accounts only."""
import json, os, tempfile, threading
from pathlib import Path
from wsgiref.simple_server import make_server, WSGIServer
from socketserver import ThreadingMixIn
class Server(ThreadingMixIn, WSGIServer):
    daemon_threads=True
from playwright.sync_api import sync_playwright, expect
from rcs.ticket_photo import _SIGNATURE, _chunk
import struct
import zlib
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
            # Exercise the non-local recognition compatibility path with a synthetic
            # transcript, without sending microphone data to any external service.
            page.on('dialog', lambda dialog: dialog.accept())
            page.add_init_script("""let recognitionStarts=0;
            class TestRecognition {
              start(){this.timer=setTimeout(()=>{recognitionStarts++;this.onresult?.({results:[[{transcript:recognitionStarts===1?'rechercher :':'scanner'}]]});if(recognitionStarts===1)this.onend?.();},50)}
              stop(){clearTimeout(this.timer);this.onend?.()} abort(){clearTimeout(this.timer)}
            }
            Object.defineProperty(window,'SpeechRecognition',{value:TestRecognition,configurable:true});
            """)
            print('browser started',flush=True)
            page.goto('http://127.0.0.1:8765/')
            print('login loaded',flush=True)
            page.locator('#username').fill('admin');page.locator('#password').fill(DEMO_PASSWORD);page.locator('#password-login').click()
            print('login submitted',flush=True)
            expect(page.locator('#dash-distribution figcaption').first).to_have_text('Répartition des dossiers')
            expect(page.locator('#dash-distribution figure')).to_have_count(6)
            expect(page.locator('#dash-distribution figure[data-chart-type="radar"]')).to_be_visible()
            expect(page.locator('#dash-distribution')).to_contain_text('Dossiers visibles par métier')
            page.locator('#dashboard-views').get_by_role('button',name='Indicateurs',exact=True).click()
            expect(page.locator('#role-kpis')).to_be_visible();expect(page.locator('#dash-distribution')).to_be_hidden()
            page.locator('#dashboard-views').get_by_role('button',name='Analyses graphiques').click()
            expect(page.locator('#role-kpis')).to_be_hidden();expect(page.locator('#dash-distribution')).to_be_visible()
            page.locator('#dashboard-views').get_by_role('button',name='Vue d’ensemble').click()
            expect(page.locator('.dashboard-coverage > summary')).to_be_visible()
            expect(page.locator('#role-dashboard')).to_be_visible();expect(page.locator('#business-panel')).to_be_hidden()
            page.locator('#nav-admin').click();expect(page.locator('#account-panel')).to_be_visible();expect(page.locator('#role-dashboard')).to_be_hidden()
            expect(page.locator('#session-metrics figure')).to_have_count(2)
            page.locator('#nav-back').click();expect(page.locator('#role-dashboard')).to_be_visible()
            page.screenshot(path=str(out/'admin-desktop.png'),full_page=True)
            page.locator('#nav-equipment').click()
            picker = page.locator('#equipment-monitor-select')
            picker.select_option('SIM-004')
            video = page.locator('video[data-monitor-video="MRI-PHANTOM-01"]')
            expect(video).to_have_js_property('videoWidth', 270)
            media = page.locator('#equipment-media')
            signal = page.locator('#equipment-flow')
            expect(signal).to_contain_text('Indice simulé')
            assert signal.bounding_box()['y'] < media.bounding_box()['y']
            expect(signal.locator('svg.chart')).to_have_count(2)
            expect(signal.get_by_role('img',name='Délai de réception simulé (ms)')).to_be_visible()
            page.get_by_role('button',name='Activer la forme d’onde').click()
            expect(page.locator('.equipment-audio')).to_contain_text('Amplitude de la piste documentaire')
            video.evaluate('player => player.play()')
            expect(video).to_have_js_property("paused", False)
            expect(page.locator('.equipment-audio .audio-waveform')).to_be_visible()
            page.locator('.equipment-journal summary').click()
            page.locator('.fleet-panel summary').click()
            expect(page.locator('.fleet-device')).to_have_count(8)
            expect(page.locator('.fleet-distribution')).to_contain_text('État du parc — rejeu')
            expect(page.locator('.fleet-distribution svg').first).to_be_visible()
            expect(page.get_by_role('button',name='RoboCare AI')).to_be_visible()
            page.locator('.replay-sound-settings summary').click()
            sound = page.get_by_role('button',name='Couper le son',exact=True)
            expect(sound).to_have_attribute('aria-pressed','false')
            expect(page.locator('.maintenance-planning article')).to_have_count(5)

            expect(page.locator('.replay-alert-latest')).to_contain_text('vigilance simulée', timeout=26000)
            expect(video).to_have_js_property('paused', False)
            expect(page.locator('.equipment-journal tbody tr').first).to_be_visible()
            sound.click()
            expect(page.get_by_role('button',name='Rétablir le son',exact=True)).to_have_attribute('aria-pressed','true')
            page.locator('.equipment-page-heading').scroll_into_view_if_needed()
            page.evaluate('window.scrollTo(0,0)')
            page.screenshot(path=str(out/'supervision-desktop.png'),full_page=True)
            page.set_viewport_size({'width':390,'height':844})
            assert signal.bounding_box()['y'] < media.bounding_box()['y']
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            page.evaluate('window.scrollTo(0,0)')
            page.screenshot(path=str(out/'supervision-mobile.png'),full_page=True)
            page.set_viewport_size({'width':1440,'height':1000})
            video.evaluate('player => player.pause()')

            page.locator('#nav-assistant').click();expect(page.locator('#maintenance-assistant')).to_be_visible()
            page.locator('#maintenance-assistant').get_by_role('button',name='Fermer',exact=True).click();expect(page.locator('#maintenance-assistant')).to_be_hidden()
            page.locator('.assistant-launcher').click();expect(page.locator('#maintenance-assistant')).to_be_visible()
            chat=page.locator('#maintenance-assistant')
            expect(chat.get_by_role('button',name='Utiliser l’IA de cet appareil')).to_have_count(0)
            expect(chat.get_by_role('button',name='Visite guidée')).to_be_visible()
            chat.get_by_role('button',name='Dicter',exact=True).click()
            expect(chat.get_by_role('textbox',name='Message à RoboCare AI')).to_have_value('rechercher : scanner')
            chat.get_by_role('button',name='Terminer la dictée',exact=True).click()
            expect(chat.get_by_role('textbox',name='Message à RoboCare AI')).to_have_value('rechercher : scanner')
            expect(chat.get_by_role('button',name='Dicter',exact=True)).to_be_visible()
            chat.get_by_role('button',name='Envoyer',exact=True).click()
            expect(chat.locator('.assistant-results')).to_contain_text('Recherche interne')
            page.locator('#logout').click();expect(page.locator('#workspace')).to_be_hidden();expect(page.locator('.assistant-launcher')).to_have_count(0)
            page.set_viewport_size({'width':390,'height':844})
            page.locator('#username').fill('finance');page.locator('#password').fill(DEMO_PASSWORD);page.locator('#password-login').click()
            expect(page.locator('#role-dashboard')).to_be_visible();expect(page.locator('#nav-admin')).to_be_hidden();expect(page.locator('#nav-assistant')).to_be_visible()
            expect(page.locator('#nav-equipment')).to_be_hidden()
            expect(page.locator('#dash-distribution')).to_contain_text('Avancement des achats')
            page.screenshot(path=str(out/'finance-mobile.png'),full_page=True)
            page.get_by_role('link',name='Dossiers & interventions').click();expect(page.locator('#business-panel')).to_be_visible();expect(page.locator('#role-dashboard')).to_be_hidden()
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            def sign_in(username):
                page.locator('#logout').click()
                page.locator('#username').fill(username)
                page.locator('#password').fill(DEMO_PASSWORD)
                page.locator('#password-login').click()
                page.get_by_role('link', name='Dossiers & interventions').click()

            sign_in('medecin')
            page.locator('#ticket-description').fill('Observation fictive lors du test.')
            page.locator('#ticket-log-file').set_input_files({
                'name':'jeu.log', 'mimeType':'text/plain', 'buffer':b'REPLAY t5 ; signal absent'})
            expect(page.locator('#ticket-log')).to_have_value('REPLAY t5 ; signal absent')
            photo = (_SIGNATURE + _chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0))
                     + _chunk(b'IDAT', zlib.compress(b'\x00\x39\x91\x80')) + _chunk(b'IEND', b''))
            page.locator('#ticket-photo').set_input_files({'name':'test.png', 'mimeType':'image/png', 'buffer':photo})
            expect(page.locator('#ticket-photo-preview')).to_be_visible()
            page.locator('#new-ticket').click()
            expect(page.locator('#status')).to_contain_text('Ticket créé')
            expect(page.locator('#ticket-photo-preview')).to_be_hidden()
            page.locator('#tasks article').filter(has_text='TICKET-').get_by_role('button',name='Messages du dossier').click()
            page.locator('#discussion-text').fill('Message de recette du médecin.')
            page.get_by_role('button', name='Envoyer le message').click()
            expect(page.locator('#discussion-log')).to_contain_text('Message de recette du médecin.')
            sign_in('manipulateur')
            page.get_by_text('Observation et journal',exact=True).click()
            expect(page.locator('.ticket-log-excerpt')).to_have_text('REPLAY t5 ; signal absent')
            page.get_by_role('button', name='Voir la photo du signalement').click()
            expect(page.locator('.ticket-attachment')).to_be_visible()
            expect(page.locator('.ticket-attachment')).to_have_js_property('naturalWidth', 1)
            page.screenshot(path=str(out/'manipulateur-photo-mobile.png'), full_page=True)
            page.get_by_role('button', name='Transmettre au technicien').click()
            sign_in('technicien')
            page.locator('#tasks article').filter(has_text='TICKET-').get_by_role('button',name='Messages du dossier').click()
            expect(page.locator('#discussion-log')).to_contain_text('Message de recette du médecin.')
            page.get_by_role('link', name='Dossiers & interventions').click()
            page.get_by_text('Observation et journal',exact=True).click()
            expect(page.locator('.ticket-log-excerpt')).to_have_text('REPLAY t5 ; signal absent')
            page.get_by_role('button', name='Voir la photo du signalement').click()
            expect(page.locator('.ticket-attachment')).to_have_js_property('naturalWidth', 1)
            assert not errors,errors
            (out/'result.json').write_text(json.dumps({'status':'PASS','scope':'synthetic local Chromium','desktop':[1440,1000],'mobile':[390,844],'page_errors':errors,'checks':['single module','back navigation','admin accounts access','floating conversational interface','logout cleanup','finance has chat and purchasing charts, no admin or machine access','no mobile horizontal overflow','mobile photo from clinical role to operator and technician','documentary video with waveform','replay and documentary player remain independent','full-width sequential signal and latency plots; mobile reflow','fleet grid','automatic simulated alert transition with sound opt-in','admin account and session charts','dashboard views and coverage','server-only chat entry and authorized search']},indent=2),encoding='utf-8')
            browser.close()
    finally:server.shutdown()

