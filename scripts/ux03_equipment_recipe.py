"""UX-03 browser recipe: filterable fleet table, equipment sheet and anomaly history.

Synthetic loopback only (replay of fixture series, no live sensor). Checks, in Chromium:
- the fleet table lists the role's equipment, priorities first, with state, service and criticality;
- filters by state ("à traiter"), service and free text;
- opening a row shows the equipment sheet and its anomaly history (state changes);
- the chart window limits the plotted points;
- the midwife only sees maternity/neonatology equipment (server-side scope);
- English labels, axe-core (no serious/critical violation), no overflow at 360 px.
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


def open_equipment(page, username):
    page.goto(BASE); page.locator("#open-login").click()
    page.locator("#username").fill(username)
    page.locator("#password").fill(DEMO_PASSWORD)
    page.locator("#password-login").click()
    expect(page.locator("#workspace")).to_be_visible()
    page.locator("#nav-equipment").click()
    expect(page.locator(".fleet-table tbody tr").first).to_be_visible()


def go_to_last_point(page):
    monitor = page.locator("#equipment-monitor")
    monitor.get_by_role("button", name="Pause", exact=True).click()
    for _ in range(10):
        if "Point 8 / 8" in page.locator("#equipment-flow").inner_text():
            return
        monitor.get_by_role("button", name="Point suivant", exact=True).click()
        page.wait_for_timeout(300)
    expect(page.locator("#equipment-flow")).to_contain_text("Point 8 / 8")


def ids(page):
    return [t.split(" · ")[-1] for t in page.locator(".fleet-table tbody .fleet-device").all_inner_texts()]


def run():
    output = Path("artifacts/ux03")
    output.mkdir(parents=True, exist_ok=True)
    report = {"scope": "synthetic_local_browser_recipe", "lot": "UX-03"}
    with tempfile.TemporaryDirectory() as root:
        _, identities = make_credentials()
        app = make_app(identities, SQLiteDemoWorkflow(root), demo_password_login=True)
        with make_server("127.0.0.1", 8765, app, handler_class=QuietHandler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(executable_path=os.environ.get("RCS_CHROMIUM_PATH") or None)
                    axe = axe_source()
                    errors = []
                    page = browser.new_page(viewport={"width": 1280, "height": 900})
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    open_equipment(page, "responsable")
                    go_to_last_point(page)

                    # Priorities first: critical, then watch, then no data, then normal.
                    expect(page.locator(".fleet-table tbody tr")).to_have_count(8)
                    assert ids(page) == ["SIM-001", "SIM-006", "SIM-003", "SIM-004", "SIM-008",
                                         "SIM-005", "SIM-002", "SIM-007"], ids(page)
                    first = page.locator(".fleet-table tbody tr").first
                    expect(first).to_contain_text("Critique")
                    expect(first).to_contain_text("Vital · prioritaire")
                    report["priority_order"] = True

                    page.locator("#fleet-filter-state").select_option("attention")
                    expect(page.locator(".fleet-table tbody tr")).to_have_count(6)
                    expect(page.locator("#fleet-count")).to_have_text("6 / 8 équipements affichés")
                    page.locator("#fleet-filter-state").select_option("all")
                    page.locator("#fleet-filter-service").select_option("Radiologie")
                    assert ids(page) == ["SIM-004", "SIM-005"], ids(page)
                    page.locator("#fleet-filter-service").select_option("")
                    page.locator("#fleet-filter-text").fill("pompe")
                    assert ids(page) == ["SIM-006"], ids(page)
                    report["filters"] = True

                    # Clear the free-text filter before asserting another equipment row.
                    page.locator("#fleet-filter-text").fill("")
                    # Missing replay signal is shown as gray / absent, never as a normal value.
                    missing = page.locator(".fleet-table tbody tr").filter(has_text="SIM-005")
                    expect(missing).to_contain_text("Sans données")
                    expect(missing).to_contain_text("—")
                    missing.get_by_role("button", name="Ouvrir la fiche Scanner SIM-005").click()
                    missing_sheet = page.locator("#equipment-sheet")
                    expect(missing_sheet).to_contain_text("Sans données")
                    expect(missing_sheet).to_contain_text("signal absent")
                    expect(page.locator("#equipment-flow")).to_contain_text("Signal absent")
                    report["missing_replay_signal"] = True

                    page.get_by_role("button", name="Ouvrir la fiche Pompe à perfusion SIM-006").click()
                    sheet = page.locator("#equipment-sheet")
                    expect(sheet.get_by_role("heading", level=3)).to_have_text("Fiche équipement · Pompe à perfusion · SIM-006")
                    expect(sheet).to_contain_text("Réanimation")
                    expect(sheet).to_contain_text("Rejeu synthétique · aucun capteur réel raccordé")
                    history = sheet.locator(".anomaly-history li")
                    expect(history).to_have_count(2)
                    expect(history.first).to_contain_text("Point 7")
                    expect(history.first).to_contain_text("Vigilance →")
                    expect(history.first).to_contain_text("Critique")
                    expect(history.nth(1)).to_contain_text("Point 5")
                    expect(page.locator("#equipment-monitor-select")).to_have_value("SIM-006")
                    report["equipment_sheet_and_anomaly_history"] = True

                    chart = page.locator("#equipment-flow svg.chart").first
                    expect(chart.locator("circle")).to_have_count(8)
                    page.locator("#equipment-window").select_option("2")
                    expect(chart.locator("circle")).to_have_count(2)
                    page.locator("#equipment-window").select_option("8")
                    report["chart_window"] = True

                    page.locator("#fleet-filter-text").fill("")
                    page.locator("#equipment-monitor").screenshot(path=str(output / "01_parc_fiche_equipement.png"),
                                                                  animations="disabled")
                    blocking, other = axe_audit(page, axe)
                    report["axe_equipment"] = blocking
                    report["axe_equipment_minor"] = other
                    assert not blocking, blocking

                    page.evaluate("applyLocale('en-US')")
                    page.locator("#equipment-monitor").get_by_role("button", name="Point suivant", exact=True).click()
                    expect(sheet.get_by_role("heading", level=3)).to_contain_text("Equipment sheet")
                    expect(page.locator(".fleet-table caption")).to_contain_text("Fleet in scope")
                    page.evaluate("applyLocale('fr-FR')")
                    report["english_labels"] = True

                    midwife = browser.new_page(viewport={"width": 360, "height": 800})
                    midwife.on("pageerror", lambda e: errors.append(str(e)))
                    open_equipment(midwife, "sage-femme")
                    assert sorted(ids(midwife)) == ["SIM-002", "SIM-003"], ids(midwife)
                    assert no_horizontal_overflow(midwife)
                    midwife.locator("#equipment-monitor").screenshot(path=str(output / "02_sage_femme_mobile.png"),
                                                                     animations="disabled")
                    report["scope_midwife"] = True
                    report["responsive_360"] = True
                    # QR target is an ordinary URL fragment, not a credential.
                    for role, asset, allowed in (("responsable", "SIM-006", True),
                                                  ("sage-femme", "SIM-006", False),
                                                  ("responsable", "SIM-999", False)):
                        qr = browser.new_page(viewport={"width": 360, "height": 800})
                        qr.on("pageerror", lambda e: errors.append(str(e)))
                        qr.goto(BASE + "#asset=" + asset)
                        expect(qr.locator("#workspace")).not_to_be_visible()
                        qr.locator("#username").fill(role)
                        qr.locator("#password").fill(DEMO_PASSWORD)
                        qr.locator("#password-login").click()
                        if allowed:
                            expect(qr.locator("#equipment-monitor-select")).to_have_value(asset)
                            expect(qr.locator("#equipment-sheet h3")).to_contain_text(asset)
                            expect(qr.locator("#nav-equipment")).to_have_attribute("aria-current", "location")
                        else:
                            expect(qr.locator("#asset-link-notice")).to_be_visible()
                            expect(qr.locator("#asset-link-notice")).not_to_contain_text(asset)
                            expect(qr.locator("#nav-equipment")).not_to_have_attribute("aria-current", "location")
                        qr.close()
                    report["qr_asset_link_scope"] = True

                    # First-load failure: no stale snapshot exists, so show the inaccessible stream.
                    unavailable = browser.new_page(viewport={"width": 1280, "height": 900})
                    unavailable.route("**/api/equipment/replay/*", lambda route: route.fulfill(
                        status=503, content_type="application/json", body='{"error":"unavailable"}'))
                    open_equipment(unavailable, "responsable")
                    expect(unavailable.locator("#equipment-monitor-status")).to_have_text("Gris — flux inaccessible")
                    expect(unavailable.locator("#equipment-monitor-time")).to_have_text("Aucun nouveau flux mesuré.")
                    report["source_unavailable_first_load"] = True
                    unavailable.close()

                    # Refresh failure after a successful snapshot: preserve the last view and mark it stale.
                    stale = browser.new_page(viewport={"width": 1280, "height": 900})
                    open_equipment(stale, "responsable")
                    expect(stale.locator("#equipment-monitor-status")).to_have_attribute("data-health", "green")
                    expect(stale.locator("#equipment-monitor-status")).to_contain_text("normal simulé")
                    stale.route("**/api/equipment/replay/*", lambda route: route.fulfill(
                        status=503, content_type="application/json", body='{"error":"unavailable"}'))
                    stale.locator("#equipment-monitor").get_by_role("button", name="Point suivant", exact=True).click()
                    expect(stale.locator("#equipment-monitor-status")).to_have_text(
                        "Gris — actualisation interrompue ; dernière vue conservée.")
                    expect(stale.locator("#equipment-monitor-time")).to_contain_text("données non actualisées")
                    expect(stale.locator(".fleet-table tbody tr")).to_have_count(8)
                    report["source_unavailable_after_snapshot"] = True
                    stale.close()

                    assert not errors, errors
                    browser.close()
            finally:
                server.shutdown()
    report["result"] = "PASS"
    report["limitations"] = "Fixture replay of 8 synthetic points; no live telemetry; no human UX validation."
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    run()
