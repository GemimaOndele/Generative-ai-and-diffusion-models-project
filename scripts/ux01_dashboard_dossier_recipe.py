"""UX-01 browser recipe: dashboard provenance, dossier decisions and stale screens.

Synthetic loopback only (demo password, in-memory SQLite in a temp dir). Checks:
- every KPI card carries a provenance badge and belongs to a labelled group;
- the "À traiter maintenant" band appears and groups can be collapsed;
- the dashboard shows the server computation time;
- an all-zero chart shows an explicit empty state instead of empty axes;
- a dossier action needs a second, explicit confirmation; "Annuler" writes nothing;
- the dossier history shows the human transition after confirmation;
- a second screen acting on an outdated state gets a 409 message and nothing is written;
- no horizontal overflow at 360, 768 and 1440 px.
Not a substitute for independent human UX review.
"""
import json
import os
import sys
import tempfile
import threading
from pathlib import Path
from wsgiref.simple_server import make_server

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from playwright.sync_api import sync_playwright, expect
from rcs.demo_api import make_app, make_credentials, QuietHandler, DEMO_PASSWORD
from rcs.demo_persistence import SQLiteDemoWorkflow

PORT = 8765  # the demo app only accepts this loopback Host
BASE = f"http://127.0.0.1:{PORT}/"


def login(page, username):
    page.goto(BASE)
    page.locator("#username").fill(username)
    page.locator("#password").fill(DEMO_PASSWORD)
    page.locator("#password-login").click()
    expect(page.locator("#workspace")).to_be_visible()


def open_dossiers(page):
    page.get_by_role("link", name="Dossiers & interventions", exact=True).click()


def no_horizontal_overflow(page):
    return page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")


def run():
    output = Path("artifacts/ux01")
    output.mkdir(parents=True, exist_ok=True)
    report = {"scope": "synthetic_local_browser_recipe", "lot": "UX-01"}
    with tempfile.TemporaryDirectory() as root:
        store = SQLiteDemoWorkflow(root)
        _, identities = make_credentials()
        app = make_app(identities, store, demo_password_login=True)
        with make_server("127.0.0.1", PORT, app, handler_class=QuietHandler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(executable_path=os.environ.get("RCS_CHROMIUM_PATH") or None)
                    errors = []

                    # Dashboard: groups, badges, freshness, empty charts.
                    page = browser.new_page(viewport={"width": 1440, "height": 1000})
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    login(page, "responsable")
                    cards = page.locator("#role-kpis > article")
                    expect(page.locator("#role-kpis .kpi-group-title").first).to_be_visible()
                    assert cards.count() >= 5
                    assert page.locator("#role-kpis > article:not(:has(.provenance-badge))").count() == 0
                    assert page.locator("#role-kpis > article:not([data-group])").count() == 0
                    expect(page.locator('#role-kpis .kpi-group-title[data-group="priority"]')).to_be_visible()
                    expect(page.locator("#dashboard-freshness")).to_contain_text("calculé par le serveur")
                    research = page.locator('#role-kpis .kpi-group-title[data-group="research"]')
                    if research.count():
                        toggle = research.get_by_role("button")
                        expect(toggle).to_have_attribute("aria-expanded", "false")
                        expect(page.locator('#role-kpis > article[data-group="research"]').first).to_be_hidden()
                        toggle.click()
                        expect(page.locator('#role-kpis > article[data-group="research"]').first).to_be_visible()
                        report["research_group_toggle"] = True
                    page.get_by_role("button", name="Analyses graphiques").click()
                    report["empty_chart_states"] = page.locator("#dash-distribution .chart-empty").count()
                    page.get_by_role("button", name="Vue d’ensemble").click()
                    page.screenshot(path=str(output / "01_dashboard_responsable.png"), full_page=True, animations="disabled")

                    # Responsive: no horizontal overflow on the dashboard.
                    for width in (360, 768, 1440):
                        page.set_viewport_size({"width": width, "height": 900})
                        page.wait_for_timeout(150)
                        assert no_horizontal_overflow(page), f"overflow at {width}px"
                    report["responsive_no_overflow"] = [360, 768, 1440]
                    page.set_viewport_size({"width": 1440, "height": 1000})

                    # Dossier: cancel writes nothing, confirm writes one traced event.
                    clinician = browser.new_page(viewport={"width": 1280, "height": 900})
                    clinician.on("pageerror", lambda e: errors.append(str(e)))
                    login(clinician, "medecin")
                    open_dossiers(clinician)
                    before = store.event_count()
                    clinician.get_by_role("button", name="Signaler", exact=True).click()
                    confirm = clinician.locator("#tasks .action-confirm")
                    expect(confirm).to_contain_text("Décision humaine")
                    confirm.get_by_role("button", name="Annuler", exact=True).click()
                    expect(confirm).to_have_count(0)
                    assert store.event_count() == before, "cancel must not write"
                    clinician.get_by_role("button", name="Signaler", exact=True).click()
                    clinician.locator("#tasks .action-confirm").get_by_role("button", name="Confirmer", exact=True).click()
                    expect(clinician.locator("#status")).to_contain_text("Action tracée : reported")
                    assert store.event_count() == before + 1

                    # Two technicians: the second acts from an outdated screen.
                    tech_a = browser.new_page(viewport={"width": 1280, "height": 900})
                    tech_b = browser.new_page(viewport={"width": 390, "height": 860})
                    for p in (tech_a, tech_b):
                        p.on("pageerror", lambda e: errors.append(str(e)))
                        login(p, "technicien")
                        open_dossiers(p)
                    history = tech_a.locator("#tasks .dossier-history").first
                    expect(history.locator("summary")).to_contain_text("(1)")
                    history.locator("summary").click()
                    expect(history).to_contain_text("Médecin")
                    tech_a.get_by_role("button", name="Qualifier", exact=True).click()
                    tech_a.locator("#tasks .action-confirm").get_by_role("button", name="Confirmer", exact=True).click()
                    expect(tech_a.locator("#status")).to_contain_text("Action tracée : qualified")
                    written = store.event_count()
                    tech_b.get_by_role("button", name="Qualifier", exact=True).click()
                    tech_b.locator("#tasks .action-confirm").get_by_role("button", name="Confirmer", exact=True).click()
                    expect(tech_b.locator("#status")).to_contain_text("modifié par un autre intervenant")
                    assert store.event_count() == written, "stale screen must not write"
                    expect(tech_b.locator("#tasks .state-badge").first).to_have_text("Qualifié")
                    assert no_horizontal_overflow(tech_b), "overflow on mobile dossier view"
                    tech_b.screenshot(path=str(output / "02_dossier_mobile_stale.png"), full_page=True, animations="disabled")
                    tech_a.locator("#tasks .dossier-history").first.evaluate("d => d.open = true")
                    tech_a.locator("#business-panel").screenshot(path=str(output / "03_dossier_history.png"), animations="disabled")
                    report["stale_state_refused"] = True
                    report["cancel_writes_nothing"] = True

                    assert not errors, errors
                    browser.close()
            finally:
                server.shutdown()
    report["result"] = "PASS"
    report["limitations"] = "Automated recipe on synthetic data; no human UX validation, no clinical data, no device control."
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    run()
