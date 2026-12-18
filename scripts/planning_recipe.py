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
- RoboCare AI proposals (from the synthetic replay alerts and forecasts) are drawn
  dashed, approved by the manager after confirmation (slot marked "IA · validée")
  or dismissed with a reason; a technician unavailability is declared and blocks
  bookings; the decisions are still there after logout and login;
- English labels, axe-core (no serious/critical violation), no CSP violation,
  list view by default, no horizontal overflow at 360 px, and the compact RoboCare AI
  button and the bottom navigation never cover the end of the page.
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
    page.goto(BASE); page.locator("#open-login").click()
    page.locator("#username").fill(username)
    page.locator("#password").fill(DEMO_PASSWORD)
    page.locator("#password-login").click()
    expect(page.locator("#workspace")).to_be_visible()
    return page


def open_planning(page):
    page.locator("#nav-planning").click()
    expect(page.locator("#planning-panel .planning-status")).to_have_text("")
    expect(page.locator("#planning-panel .planning-body > *").first).to_be_visible()


REAL = ".planning-body .planning-slot:not(.origin-ai_proposal)"   # AI proposals are drawn but not real yet


def slot(page, title):
    return page.locator("#planning-panel .planning-body .planning-slot", has_text=title).first


def confirm(page, box_legend, button):
    box = page.locator("#planning-panel .planning-detail fieldset, #planning-panel .planning-create fieldset, "
                       "#planning-panel .planning-insight fieldset").filter(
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

                    # --- No-capacity proposal cannot be approved with a fake default date ---
                    def no_capacity_response(route):
                        response = route.fetch()
                        payload = response.json()
                        proposals = payload.get("proposals", [])
                        assert proposals, "the demo must expose at least one proposal"
                        proposals[0]["start"] = None
                        proposals[0]["no_capacity"] = True
                        route.fulfill(response=response, json=payload)
                    m.route(re.compile(r".*/api/planning/.*"), no_capacity_response)
                    open_planning(m)
                    m.locator(".planning-proposals li.planning-proposal button").first.click()
                    no_capacity_detail = m.locator(".planning-detail")
                    approval = no_capacity_detail.locator("fieldset", has=m.locator("legend", has_text="Validation humaine"))
                    approval_date = approval.locator("input[type=date]")
                    approval_button = approval.get_by_role("button", name="Valider et planifier…")
                    expect(approval_date).to_have_value("")
                    expect(approval_button).to_be_disabled()
                    approval_date.fill(m.evaluate("new Date(Date.now()+86400000).toISOString().slice(0,10)"))
                    expect(approval_button).to_be_enabled()
                    report["no_capacity_requires_explicit_date"] = True
                    m.unroute(re.compile(r".*/api/planning/.*"))
                    m.locator(".planning-detail button", has_text="Fermer").click()
                    m.get_by_role("button", name="Aujourd’hui").click()
                    expect(m.locator(".planning-views button[aria-pressed=true]")).to_have_text("Semaine")
                    expect(m.locator(REAL)).to_have_count(14)
                    for kind in ("controle", "preventif", "predictif", "correctif", "stock"):
                        assert m.locator(f".planning-body .planning-slot.kind-{kind}").count() >= 1, kind
                    m.screenshot(path=str(SHOTS / "01-semaine-responsable.png"), full_page=True)
                    m.locator(".planning-chip.kind-correctif").click()
                    expect(m.locator(REAL)).to_have_count(13)
                    m.locator(".planning-chip.kind-correctif").click()
                    m.locator("#planning-tech").select_option("none")
                    expect(m.locator(REAL)).to_have_count(2)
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
                    expect(m.locator(REAL)).to_have_count(14)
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
                    expect(other.locator(REAL)).to_have_count(15)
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
                    expect(m.locator(".planning-body .planning-table tbody tr:not(.origin-ai_proposal)")).to_have_count(14)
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

                    # --- RoboCare AI proposals: approve one, dismiss one -------------------
                    m.get_by_role("button", name="Aujourd’hui").click()
                    m.locator(".planning-views button[data-view=week]").click()
                    expect(m.locator(".planning-status")).to_have_text("")
                    proposals = m.locator(".planning-proposals li.planning-proposal button")
                    expect(proposals.first).to_be_visible()
                    count = proposals.count()
                    first_label = proposals.first.inner_text()
                    m.screenshot(path=str(SHOTS / "10-propositions-ia.png"), full_page=True)
                    report["axe_proposals"] = axe(m, source)
                    proposals.first.click()
                    expect(detail).to_contain_text("Proposition RoboCare AI")
                    expect(detail).to_contain_text("pas une probabilité clinique de panne")
                    m.screenshot(path=str(SHOTS / "11-proposition-detail.png"), full_page=True)
                    # No-capacity proposals now have no default date (#89). On late-day runs
                    # a suggested slot may also be in the past. Supply an explicit future
                    # working date instead of submitting an empty or historical slot.
                    from datetime import datetime, timedelta
                    from zoneinfo import ZoneInfo
                    approval = m.locator(".planning-detail fieldset", has=m.locator("legend", has_text="Validation humaine"))
                    approval_date = approval.locator("label", has_text="Jour").locator('input[type="date"]')
                    approval_time = approval.locator("label", has_text="Heure").locator("select")
                    paris_now = datetime.now(ZoneInfo("Europe/Paris"))
                    date_value = approval_date.input_value()
                    selected_day = datetime.strptime(date_value, "%Y-%m-%d").date() if date_value else None
                    selected_time = approval_time.input_value()
                    if selected_day is None or selected_day < paris_now.date() or (selected_day == paris_now.date() and selected_time <= paris_now.strftime("%H:%M")):
                        next_day = max(selected_day or paris_now.date(), paris_now.date()) + timedelta(days=1)
                        while next_day.weekday() >= 5:
                            next_day += timedelta(days=1)
                        approval_date.fill(next_day.isoformat())
                        approval_time.select_option("09:00")
                    confirm(m, "Validation humaine", "Valider et planifier…")
                    try:
                        expect(m.locator(".planning-status")).to_have_text("Proposition validée et planifiée.")
                    except AssertionError as exc:
                        detail_error = m.locator(".planning-error")
                        reason = detail_error.inner_text() if detail_error.count() else "aucun message .planning-error"
                        raise AssertionError(f"{exc}; erreur de planification: {reason}") from exc
                    expect(detail).to_contain_text("Proposition IA validée par le responsable biomédical")
                    expect(m.locator(".planning-body .planning-slot.origin-ai_accepted")).to_have_count(1)
                    expect(m.locator(".planning-proposals li.planning-proposal")).to_have_count(count - 1)
                    report["proposal_approved"] = first_label
                    if count > 1:
                        m.locator(".planning-proposals li.planning-proposal button").first.click()
                        detail.locator("fieldset", has=m.locator("legend", has_text="Écarter la proposition")).locator("input").fill("Vérifié sur place (exercice)")
                        confirm(m, "Écarter la proposition", "Écarter…")
                        expect(m.locator(".planning-status")).to_have_text("Proposition écartée.")
                        expect(m.locator(".planning-proposals")).to_contain_text("proposition écartée cette semaine")
                        report["proposal_dismissed"] = True
                    m.screenshot(path=str(SHOTS / "12-proposition-validee.png"), full_page=True)

                    # --- Technician unavailability, then logout / login ------------------
                    from datetime import date, timedelta
                    target = date.today() - timedelta(days=date.today().weekday()) + timedelta(days=16)  # Wednesday in 2 weeks
                    absence = m.locator(".planning-availability fieldset")
                    absence.locator("label", has_text="Technicien").locator("select").select_option(label="technicien")
                    absence.locator("input[type=date]").fill(target.isoformat())
                    absence.locator("label", has_text="Heure").locator("select").select_option("16:00")
                    absence.locator("label", has_text="Durée").locator("select").select_option("60")
                    confirm(m, "Déclarer une indisponibilité", "Déclarer…")
                    expect(m.locator(".planning-status")).to_have_text("Indisponibilité enregistrée.")
                    expect(m.locator(".planning-body .planning-slot.kind-absence")).to_have_count(1)
                    expect(detail).to_contain_text("Indisponibilité déclarée")
                    m.screenshot(path=str(SHOTS / "13-indisponibilite.png"), full_page=True)
                    m.locator("#logout").click()
                    expect(m.locator("#workspace")).to_be_hidden()
                    m.locator("#username").fill("responsable")
                    m.locator("#password").fill(DEMO_PASSWORD)
                    m.locator("#password-login").click()
                    expect(m.locator("#workspace")).to_be_visible()
                    open_planning(m)
                    m.locator(".planning-views button[data-view=week]").click()
                    m.locator(".planning-nav button[aria-label='Période suivante']").click()
                    expect(m.locator(".planning-status")).to_have_text("")
                    m.locator(".planning-nav button[aria-label='Période suivante']").click()
                    expect(m.locator(".planning-status")).to_have_text("")
                    expect(m.locator(".planning-body .planning-slot.kind-absence")).to_have_count(1)
                    report["absence_and_persistence_after_relogin"] = target.isoformat()

                    # --- Technician: own slot lifecycle ----------------------------------
                    tech = login(browser, "technicien"); pages.append(tech)
                    open_planning(tech)
                    expect(tech.get_by_role("button", name="+ Nouveau créneau")).to_be_hidden()
                    tech.locator("#planning-tech").select_option("mine")
                    mine = tech.locator(REAL).count()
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
                    titles = doc.locator(REAL + " strong").all_inner_texts()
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
                    # Compact AI button above the bottom navigation; the end of the page scrolls clear of both.
                    launcher = mob.locator(".assistant-launcher").bounding_box()
                    nav = mob.locator(".workspace aside").bounding_box()
                    assert launcher["width"] <= 56 and launcher["y"] + launcher["height"] <= nav["y"] + 1, (launcher, nav)
                    mob.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
                    mob.wait_for_timeout(200)
                    note = mob.locator("#planning-panel .planning-note").bounding_box()
                    assert note["y"] + note["height"] <= launcher["y"], (note, launcher)
                    mob.screenshot(path=str(SHOTS / "14-mobile-bas-de-page.png"))
                    report["mobile_360_list_default_no_overflow"] = True
                    report["mobile_fab_and_nav_clear"] = {"launcher": launcher, "nav_top": nav["y"]}

                    errors = [e for p in pages for e in p.errors]
                    report["page_errors_or_csp"] = errors
                    blocking = [v for k in ("axe_week", "axe_detail", "axe_month", "axe_proposals") for v in (report[k] or [])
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

