"""UX-04 browser recipe: named assignment, reassignment and closure after review.

Synthetic loopback only. A second technician account is created through the
existing admin invitation flow. Checks, in Chromium:
- the manager assigns the dossier to a named technician after an explicit confirmation;
- the assigned technician sees "(vous)" and the "Assignées à moi" filter; the other
  technician sees the assignee and has no technician action;
- reassignment transfers the action to the new technician and is shown in the history;
- the technician records the work; only the manager closes it, after confirmation;
- English labels and axe-core (no serious/critical violation) on the dossier page.
Not a substitute for an independent human review.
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
from ux01_dashboard_dossier_recipe import axe_source, axe_audit, no_horizontal_overflow

BASE = "http://127.0.0.1:8765/"
SECOND = ("tech-deux", "LocalTest2026!x")


def login(page, username, password=DEMO_PASSWORD):
    page.goto(BASE); page.locator("#open-login").click()
    page.locator("#username").fill(username)
    page.locator("#password").fill(password)
    page.locator("#password-login").click()
    expect(page.locator("#workspace")).to_be_visible()


def dossiers(page):
    page.get_by_role("link", name="Dossiers & interventions", exact=True).click()
    return page.locator("#tasks .dossier-card").filter(has_text="DEMO-INCIDENT")


def confirm(page):
    page.locator("#tasks .action-confirm").get_by_role("button", name="Confirmer", exact=True).click()


def run():
    output = Path("artifacts/ux04")
    output.mkdir(parents=True, exist_ok=True)
    report = {"scope": "synthetic_local_browser_recipe", "lot": "UX-04"}
    with tempfile.TemporaryDirectory() as root:
        store = SQLiteDemoWorkflow(root)
        _, identities = make_credentials()
        with make_server("127.0.0.1", 8765, make_app(identities, store, demo_password_login=True),
                         handler_class=QuietHandler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(executable_path=os.environ.get("RCS_CHROMIUM_PATH") or None)
                    errors = []
                    axe = axe_source()
                    page = browser.new_page(viewport={"width": 1280, "height": 900})
                    page.on("pageerror", lambda e: errors.append(str(e)))

                    # Second technician via the existing invitation flow.
                    login(page, "admin")
                    page.locator("#nav-admin").click()
                    page.locator("#invite-role").select_option("biomedical_technician")
                    page.locator("#create-invite").click()
                    expect(page.locator("#invite-code")).not_to_have_value("")
                    invitation = page.locator("#invite-code").input_value()
                    page.locator("#logout").click()
                    page.locator("#email-show-signup").click(); expect(page.locator("#invitation")).to_be_visible()
                    page.locator("#invitation").fill(invitation)
                    page.locator("#register-username").fill(SECOND[0])
                    page.locator("#register-password").fill(SECOND[1])
                    page.locator("#register-confirm-password").fill(SECOND[1])
                    page.locator("#register").click()
                    expect(page.locator("#registration-status")).to_contain_text("créé")

                    # Clinician reports, manager assigns "technicien".
                    login(page, "medecin")
                    dossiers(page).get_by_role("button", name="Signaler", exact=True).click()
                    confirm(page)
                    expect(page.locator("#status")).to_contain_text("Action tracée : reported")
                    login(page, "responsable")
                    card = dossiers(page)
                    expect(card.locator(".dossier-assignee")).to_contain_text("Non assigné")
                    card.get_by_label("Assigner").select_option(label="technicien")
                    card.get_by_role("button", name="Assigner", exact=True).click()
                    expect(page.locator("#tasks .action-confirm")).to_contain_text("Seul ce technicien")
                    confirm(page)
                    expect(page.locator("#status")).to_contain_text("Assignation tracée : technicien")
                    expect(dossiers(page).locator(".dossier-assignee")).to_contain_text("technicien")

                    # The other technician sees the assignee, has no action.
                    login(page, *SECOND)
                    card = dossiers(page)
                    expect(card.locator(".dossier-assignee")).to_contain_text("technicien")
                    expect(card.get_by_role("button", name="Qualifier", exact=True)).to_have_count(0)
                    page.get_by_role("button", name="Assignées à moi").click()
                    expect(page.locator("#tasks .dossier-filter-empty")).to_be_visible()

                    # Assigned technician qualifies; manager validates then reassigns the intervention.
                    login(page, "technicien")
                    card = dossiers(page)
                    expect(card.locator(".dossier-assignee")).to_contain_text("(vous)")
                    page.get_by_role("button", name="Assignées à moi").click()
                    expect(card).to_be_visible()
                    card.get_by_role("button", name="Qualifier", exact=True).click()
                    confirm(page)
                    expect(page.locator("#status")).to_contain_text("Action tracée : qualified")
                    login(page, "responsable")
                    dossiers(page).get_by_role("button", name="Valider techniquement", exact=True).click()
                    confirm(page)
                    expect(page.locator("#status")).to_contain_text("Action tracée : technically_validated")
                    card = dossiers(page)
                    card.get_by_label("Réassigner").select_option(label=SECOND[0])
                    card.get_by_role("button", name="Réassigner", exact=True).click()
                    expect(page.locator("#tasks .action-confirm")).to_contain_text("de technicien à " + SECOND[0])
                    confirm(page)
                    expect(page.locator("#status")).to_contain_text("Assignation tracée : " + SECOND[0])

                    login(page, "technicien")
                    expect(dossiers(page).get_by_role("button", name="Enregistrer l'intervention", exact=True)).to_have_count(0)
                    login(page, *SECOND)
                    dossiers(page).get_by_role("button", name="Enregistrer l'intervention", exact=True).click()
                    confirm(page)
                    expect(page.locator("#status")).to_contain_text("Action tracée : recorded")
                    recorded_card = dossiers(page)
                    expect(recorded_card.get_by_role("button", name="Clôturer l'intervention")).to_have_count(0)
                    expect(recorded_card.locator(".state-badge")).to_have_text("Intervention consignée")
                    recorded_card.locator(".dossier-history summary").click()
                    expect(recorded_card.locator(".dossier-history")).to_contain_text("Enregistrer l'intervention")
                    # Capture the technician's recorded state before the manager closes it.
                    page.locator("#business-panel").screenshot(
                        path=str(output / "00_dossier_recorded_avant_cloture.png"),
                        animations="disabled",
                    )

                    # Manager reviews and closes; history shows the whole trail.
                    login(page, "responsable")
                    card = dossiers(page)
                    card.get_by_role("button", name="Clôturer l'intervention", exact=True).click()
                    expect(page.locator("#tasks .action-confirm")).to_contain_text("Décision humaine")
                    confirm(page)
                    expect(page.locator("#status")).to_contain_text("Action tracée : closed")
                    card = dossiers(page)
                    expect(card.locator(".state-badge")).to_have_text("Intervention clôturée")
                    card.locator(".dossier-history summary").click()
                    history = card.locator(".dossier-history")
                    expect(history).to_contain_text("Assignation → technicien")
                    expect(history).to_contain_text("Réassignation → " + SECOND[0])
                    expect(history).to_contain_text("Clôturer l'intervention")
                    assert no_horizontal_overflow(page)
                    page.locator("#business-panel").screenshot(path=str(output / "01_dossier_cloture_historique.png"), animations="disabled")
                    blocking, other = axe_audit(page, axe)
                    if blocking is not None:
                        assert not blocking, blocking
                        report["axe_full_page"] = other
                    report["axe"] = "axe-core" if axe else "ND (axe-core not available)"

                    # English labels on the same dossier.
                    page.locator("#settings-menu > summary").click()
                    page.locator("#profile-ui-locale").select_option("en-US")
                    page.keyboard.press("Escape")
                    expect(page.locator("#tasks .dossier-card .state-badge").first).to_have_text("Intervention closed")
                    expect(page.locator("#tasks .dossier-assignee").first).to_contain_text("Assigned technician")

                    # Mobile, technician view.
                    mobile = browser.new_page(viewport={"width": 390, "height": 860})
                    mobile.on("pageerror", lambda e: errors.append(str(e)))
                    login(mobile, *SECOND)
                    dossiers(mobile)
                    assert no_horizontal_overflow(mobile)
                    mobile.screenshot(path=str(output / "02_technicien_mobile.png"), full_page=True, animations="disabled")
                    assert not errors, errors
                    browser.close()
            finally:
                server.shutdown()
    report.update(result="PASS", assignment=True, reassignment=True, closure_by_manager_only=True,
                  limitations="Automated recipe on synthetic data; no human UX validation, no device control.")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    run()
