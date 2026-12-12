"""Planning lot browser recipe: maintenance schedule (week / day / month / list).

Synthetic loopback only: a fictional weekly plan plus human decisions stored in a
temporary SQLite database. Checks, in Chromium:
- the manager sees the week grid with the five colour-coded types and can filter them;
- assign, reschedule (refused double booking), create and cancel, each after a
  two-step confirmation, with the slot history;
- a stale decision (slot changed in another session) is refused and nothing is saved;
- the technician starts and completes his own slot; he cannot reassign;
- the physician only sees radiology slots, read-only, without technician names;
- procurement only sees stock slots; finance has no planning entry;
- English labels, axe-core (no serious/critical violation), no CSP violation,
  list view by default and no horizontal overflow at 360 px.
Not a substitute for an independent human review.
"""
import json
import os
import re
import sys
import tempfile
import threading
from pathlib import Path
from wsgiref.simple_server import make_server

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from playwright.sync_api import sync_playwright, expect
from rcs.demo_api import make_app, make_credentials, QuietHandler, DEMO_PASSWORD
from rcs.demo_persistence import SQLiteDemoWorkflow
from ux01_dashboard_dossier_recipe import axe_source, no_horizontal_overflow

BASE = "http://127.0.0.1:8765/"
SHOTS = Path(os.environ.get("RCS_PLANNING_SHOTS", "artifacts/planning"))


def login(browser, username, width=1360, height=950):
    page = browser.new_page(viewport={"width": width, "height": height})
    page.errors = []
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    page.on("console", lambda m: page.errors.append(m.text) if "Content Security Policy" in m.text else None)
    page.goto(BASE)
    page.locator("#username").fill(username)
    page.locator("#password").fill(DEMO_PASSWORD)
    page.locator("#password-login").click()
    expect(page.locator("#workspace")).to_be_visible()
    return page


def open_planning(page):
    page.locator("#nav-planning").click()
    expect(page.locator("#planning-panel .planning-status")).to_have_text("")
    expect(page.locator("#planning-panel .planning-body > *").first).to_be_visible()


def slot(page, title):
    return page.locator("#planning-panel .planning-body .planning-slot", has_text=title).first


def confirm(page, box_legend, button):
    box = page.locator("#planning-panel .planning-detail fieldset, #planning-panel .planning-create fieldset").filter(
        has=page.locator(f"legend:text-is('{box_legend}')"))
    box.get_by_role("button", name=button).click()
    expect(box.locator(".planning-confirm")).to_be_visible()
    box.locator(".planning-confirm").get_by_role("button", name="Confirmer").click()
    return box


def axe(page, source):
    if source is None:
        return None
    page.evaluate(source + "\n;0")
    script = """async () => {
        const r = await axe.run({include: [["#planning-panel"]]}, {runOnly: {type: "tag",
            values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]}});
        return r.violations.map(v => ({id: v.id, impact: v.impact, nodes: v.nodes.length,
            targets: v.nodes.slice(0, 3).map(n => n.target.join(" "))}));
    }"""
    return page.evaluate(script)


def run():
    SHOTS.mkdir(parents=True, exist_ok=True)
    report = {"scope": "synthetic_local_browser_recipe", "lot": "planning"}
    with tempfile.TemporaryDirectory() as root:
        _, identities = make_credentials()
        app = make_app(identities, SQLiteDemoWorkflow(root), demo_password_login=True)
        with make_server("127.0.0.1", 8765, app, handler_class=QuietHandler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(executable_path=os.environ.get("RCS_CHROMIUM_PATH") or None)
                    source = axe_source()
                    pages = []

                    # --- Manager: week view, legend filters --------------------------------
                    m = login(browser, "responsable"); pages.append(m)
                    open_planning(m)
                    expect(m.locator(".planning-views button[aria-pressed=true]")).to_have_text("Semaine")
                    expect(m.locator(".planning-body .planning-slot")).to_have_count(14)
                    for kind in ("controle", "preventif", "predictif", "correctif", "stock"):
                        assert m.locator(f".planning-body .planning-slot.kind-{kind}").count() >= 1, kind
                    m.screenshot(path=str(SHOTS / "01-semaine-responsable.png"), full_page=True)
                    m.locator(".planning-chip.kind-correctif").click()
                    expect(m.locator(".planning-body .planning-slot")).to_have_count(13)
                    m.locator(".planning-chip.kind-correctif").click()
                    m.locator("#planning-tech").select_option("none")
                    expect(m.locator(".planning-body .planning-slot")).to_have_count(2)
                    m.locator("#planning-tech").select_option("all")
                    report["week_14_slots_5_types_filters"] = True
                    report["axe_week"] = axe(m, source)

                    # --- Assign the unassigned predictive check ----------------------------
                    slot(m, "Vérification prédictive du respirateur").click()
                    detail = m.locator(".planning-detail")
                    expect(detail).to_be_visible()
                    expect(detail).to_contain_text("Non assigné")
                    detail.locator("fieldset", has=m.locator("legend", has_text="Technicien assigné")).locator("select").select_option(label="technicien")
                    confirm(m, "Technicien assigné", "Assigner…")
                    expect(m.locator(".planning-status")).to_have_text("Assignation enregistrée.")
                    expect(detail).to_contain_text("technicien")
                    detail.locator("summary", has_text="Historique du créneau").click()
                    expect(detail.locator(".planning-history li")).to_have_count(1)
                    expect(detail.locator(".planning-history")).to_contain_text("Assignation")
                    report["axe_detail"] = axe(m, source)
                    m.screenshot(path=str(SHOTS / "02-fiche-creneau-assignation.png"), full_page=True)

                    # --- Double booking refused ------------------------------------------
                    slot(m, "Intervention corrective pompe").click()
                    detail.locator("fieldset", has=m.locator("legend", has_text="Technicien assigné")).locator("select").select_option(label="technicien")
                    confirm(m, "Technicien assigné", "Assigner…")
                    expect(m.locator(".planning-status")).to_have_text("Assignation enregistrée.")
                    move = detail.locator("fieldset", has=m.locator("legend", has_text="Déplacer le créneau"))
                    move.locator("select").first.select_option("08:00")
                    confirm(m, "Déplacer le créneau", "Déplacer…")
                    expect(detail.locator(".planning-error")).to_contain_text("Double réservation refusée", timeout=15000)
                    expect(detail.locator(".planning-error")).to_contain_text("même technicien")
                    m.screenshot(path=str(SHOTS / "03-double-reservation-refusee.png"), full_page=True)
                    move.locator("select").first.select_option("16:00")
                    confirm(m, "Déplacer le créneau", "Déplacer…")
                    expect(m.locator(".planning-status")).to_have_text("Créneau déplacé.")
                    expect(slot(m, "Intervention corrective pompe")).to_contain_text("16:00")
                    report["double_booking_refused_then_moved"] = True

                    # --- Create a slot (next week) ---------------------------------------
                    m.locator(".planning-nav button[aria-label='Période suivante']").click()
                    expect(m.locator(".planning-body .planning-slot")).to_have_count(14)
                    m.get_by_role("button", name="+ Nouveau créneau").click()
                    form = m.locator(".planning-create")
                    form.locator("label", has_text="Type").locator("select").select_option("correctif")
                    form.locator("label", has_text="Équipement").locator("select").select_option("SIM-004")
                    form.locator("label", has_text="Intitulé").locator("input").fill("Remplacement bobine (exercice)")
                    week_start = m.locator(".planning-period").inner_text()
                    form.locator("label", has_text="Heure").locator("select").select_option("16:00")
                    form.locator("label", has_text="Technicien").locator("select").select_option(label="technicien")
                    day_value = form.locator("input[type=date]").input_value()
                    confirm(m, "Créneau", "Créer…")
                    expect(m.locator(".planning-status")).to_have_text("Créneau créé.")
                    expect(form).to_be_hidden()
                    expect(slot(m, "Remplacement bobine")).to_be_visible()
                    report["created_slot"] = {"day": day_value, "period": week_start}

                    # --- Stale decision from a second session ----------------------------
                    other = login(browser, "responsable"); pages.append(other)
                    open_planning(other)
                    other.locator(".planning-nav button[aria-label='Période suivante']").click()
                    expect(other.locator(".planning-body .planning-slot")).to_have_count(15)
                    slot(m, "Remplacement bobine").click()
                    slot(other, "Remplacement bobine").click()
                    other.locator(".planning-detail fieldset", has=other.locator("legend", has_text="Annulation")).locator("input").fill("Exercice annulé")
                    confirm(other, "Annulation", "Annuler le créneau…")
                    expect(other.locator(".planning-status")).to_have_text("Créneau annulé.")
                    other.close(); pages.remove(other)
                    move = detail.locator("fieldset", has=m.locator("legend", has_text="Déplacer le créneau"))
                    move.locator("select").first.select_option("17:00")
                    confirm(m, "Déplacer le créneau", "Déplacer…")
                    expect(m.locator(".planning-status")).to_contain_text("modifié par quelqu’un d’autre")
                    expect(m.locator(".planning-detail")).to_contain_text("Exercice annulé")
                    expect(slot(m, "Remplacement bobine")).to_have_class(re.compile("state-cancelled"))
                    report["stale_refused"] = True

                    # --- Day / month / list views ----------------------------------------
                    m.get_by_role("button", name="Aujourd’hui").click()
                    for view, name in (("day", "Jour"), ("month", "Mois"), ("list", "Liste")):
                        m.locator(f".planning-views button[data-view={view}]").click()
                        expect(m.locator(f".planning-views button[data-view={view}]")).to_have_attribute("aria-pressed", "true")
                        expect(m.locator(".planning-status")).to_have_text("")
                        m.screenshot(path=str(SHOTS / f"04-vue-{name.lower()}.png"), full_page=True)
                    expect(m.locator(".planning-table tbody tr")).to_have_count(14)
                    m.locator(".planning-views button[data-view=month]").click()
                    expect(m.locator(".planning-month-day")).to_have_count(42)
                    report["views"] = ["day", "week", "month", "list"]
                    report["axe_month"] = axe(m, source)

                    # --- English ---------------------------------------------------------
                    m.evaluate("applyLocale('en-US')")
                    expect(m.locator(".planning-views button[data-view=week]")).to_have_text("Week")
                    expect(m.locator("#nav-planning")).to_contain_text("Schedule")
                    m.locator(".planning-views button[data-view=week]").click()
                    expect(m.locator(".planning-chip.kind-controle")).to_contain_text("Inspection")
                    m.screenshot(path=str(SHOTS / "05-week-english.png"), full_page=True)
                    m.evaluate("applyLocale('fr-FR')")
                    report["english"] = True

                    # --- Technician: own slot lifecycle ----------------------------------
                    tech = login(browser, "technicien"); pages.append(tech)
                    open_planning(tech)
                    expect(tech.get_by_role("button", name="+ Nouveau créneau")).to_be_hidden()
                    tech.locator("#planning-tech").select_option("mine")
                    mine = tech.locator(".planning-body .planning-slot").count()
                    assert mine >= 10, mine
                    slot(tech, "Vérification prédictive du respirateur").click()
                    tdetail = tech.locator(".planning-detail")
                    expect(tdetail.locator("legend", has_text="Technicien assigné")).to_have_count(0)
                    confirm(tech, "Démarrage", "Démarrer l’intervention…")
                    expect(tech.locator(".planning-status")).to_have_text("Intervention démarrée.")
                    tdetail.locator("textarea").fill("Contrôle effectué, aucun écart (exercice).")
                    confirm(tech, "Clôture du créneau", "Terminer…")
                    expect(tech.locator(".planning-status")).to_have_text("Créneau terminé.")
                    expect(tdetail).to_contain_text("Créneau clôturé : consultation seule.")
                    expect(slot(tech, "Vérification prédictive du respirateur")).to_have_class(re.compile("state-done"))
                    tech.screenshot(path=str(SHOTS / "06-technicien-termine.png"), full_page=True)
                    report["technician_start_complete"] = True

                    # --- Physician / procurement / finance scopes ------------------------
                    doc = login(browser, "medecin"); pages.append(doc)
                    open_planning(doc)
                    titles = doc.locator(".planning-body .planning-slot strong").all_inner_texts()
                    assert sorted(titles) == ["Maintenance préventive IRM", "Vérification prédictive du scanner"], titles
                    slot(doc, "Maintenance préventive IRM").click()
                    expect(doc.locator(".planning-detail")).to_contain_text("Consultation seule pour votre rôle.")
                    expect(doc.locator(".planning-detail")).to_contain_text("Technicien biomédical")
                    expect(doc.locator(".planning-detail")).not_to_contain_text("technicien ")
                    expect(doc.locator(".planning-detail summary", has_text="Historique")).to_have_count(0)
                    doc.screenshot(path=str(SHOTS / "07-medecin-radiologie.png"), full_page=True)
                    buyer = login(browser, "achats"); pages.append(buyer)
                    open_planning(buyer)
                    kinds = buyer.evaluate("[...document.querySelectorAll('.planning-body .planning-slot')].map(b => [...b.classList].find(c => c.startsWith('kind-')))")
                    assert kinds and set(kinds) == {"kind-stock"}, kinds
                    fin = login(browser, "finance"); pages.append(fin)
                    expect(fin.locator("#nav-planning")).to_be_hidden()
                    report["scopes"] = {"clinical": titles, "procurement": len(kinds), "finance_hidden": True}

                    # --- Mobile 360 px ---------------------------------------------------
                    mob = login(browser, "responsable", 360, 800); pages.append(mob)
                    mob.locator("#nav-planning").click()
                    expect(mob.locator(".planning-views button[aria-pressed=true]")).to_have_text("Liste")
                    expect(mob.locator(".planning-status")).to_have_text("")
                    assert no_horizontal_overflow(mob)
                    mob.screenshot(path=str(SHOTS / "08-mobile-liste.png"), full_page=True)
                    mob.locator(".planning-views button[data-view=day]").click()
                    expect(mob.locator(".planning-status")).to_have_text("")
                    while mob.locator(".planning-body .planning-slot").count() == 0:
                        mob.locator(".planning-nav button[aria-label='Période précédente']").click()
                        expect(mob.locator(".planning-status")).to_have_text("")
                    assert no_horizontal_overflow(mob)
                    mob.screenshot(path=str(SHOTS / "09-mobile-jour.png"), full_page=True)
                    report["mobile_360_list_default_no_overflow"] = True

                    errors = [e for p in pages for e in p.errors]
                    report["page_errors_or_csp"] = errors
                    blocking = [v for k in ("axe_week", "axe_detail", "axe_month") for v in (report[k] or [])
                                if v["impact"] in {"serious", "critical"}]
                    report["axe_blocking"] = blocking
                    report["axe_ran"] = source is not None
                    browser.close()
                    assert not errors, errors
                    assert not blocking, blocking
            finally:
                server.shutdown()
    (SHOTS / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    print(json.dumps({"planning_recipe": "PASS", "shots": str(SHOTS)}, ensure_ascii=False))


if __name__ == "__main__":
    run()
