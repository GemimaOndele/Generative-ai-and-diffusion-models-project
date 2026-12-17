"""Maintenance planning for the synthetic preview (lot Planification).

A weekly synthetic preventive plan (computed, never stored) plus an append-only
event log of human decisions: create, reschedule, assign, start, complete,
cancel. The current state of every slot is the fold of its events, so the full
history is kept by construction. Times are local wall-clock times of the demo
site (Europe/Paris), minute precision. No automatic action is ever taken on an
equipment: the plan only organizes human work.
"""
from datetime import date, datetime, timedelta, timezone
import json
import re
from uuid import uuid4

from .access_policy import Role
from .equipment_monitor import DEVICES

KINDS = ("controle", "preventif", "predictif", "correctif", "stock")
ABSENCE = "absence"                            # technician unavailability (not a work slot)
STATES = ("planned", "in_progress", "done", "cancelled")
ACTIONS = ("create", "reschedule", "assign", "start", "complete", "cancel",
           "absence", "accept_proposal", "dismiss_proposal")
ORIGINS = ("synthetic_plan", "human", "ai_accepted")   # ai_proposal is computed, never stored
PROPOSAL_DAYS = 14                             # search window for a free slot
REMINDER_HOURS = 24
DAY_START, DAY_END = 7 * 60, 20 * 60          # bookable window, minutes since midnight
MAX_DAYS = 42
EVENT_LIMIT = 5000
TECHNICIAN = "DEMO-" + Role.TECHNICIAN.value
DEVICE = {d[0]: {"id": d[0], "family": d[1], "service": d[2]} for d in DEVICES}

# Synthetic weekly preventive plan: (weekday 0=Mon, "HH:MM", minutes, kind, equipment, title, assigned)
TEMPLATE = (
    (0, "08:00", 60, "controle", "SIM-001", "Contrôle de sécurité du respirateur", True),
    (1, "08:00", 60, "controle", "SIM-006", "Contrôle de sécurité des pompes", True),
    (2, "08:00", 60, "controle", "SIM-002", "Contrôle de l'incubateur", True),
    (3, "08:00", 60, "controle", "SIM-007", "Contrôle du moniteur multiparamétrique", True),
    (4, "08:00", 60, "controle", "SIM-003", "Contrôle de l'échographe", True),
    (0, "10:00", 120, "preventif", "SIM-004", "Maintenance préventive IRM", True),
    (1, "10:00", 120, "predictif", "SIM-005", "Vérification prédictive du scanner", True),
    (2, "10:00", 90, "preventif", "SIM-002", "Maintenance préventive incubateur", True),
    (3, "10:00", 90, "predictif", "SIM-001", "Vérification prédictive du respirateur", False),
    (4, "10:00", 120, "stock", None, "Inventaire des pièces de rechange", True),
    (0, "14:00", 90, "correctif", "SIM-006", "Intervention corrective pompe à perfusion", False),
    (2, "14:00", 60, "stock", None, "Réception de pièces", True),
    (3, "14:00", 60, "controle", "SIM-008", "Contrôle qualité laboratoire", True),
    (4, "15:00", 60, "controle", None, "Bilan hebdomadaire de maintenance", True),
)
_ID = re.compile(r"^(?:PLAN-\d{4}W\d{2}-\d{2}|SLOT-[0-9a-f]{12}|ABS-[0-9a-f]{12})$")
_PROPOSAL = re.compile(r"^AIP-SIM-\d{3}-\d{4}W\d{2}$")
_WHEN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$")


class PlanningUnavailable(Exception):
    """Persistent planning table missing (PostgreSQL migration v10 not applied)."""


class PlanningConflict(Exception):
    def __init__(self, code, detail=None):
        super().__init__(code)
        self.code = code
        self.detail = detail or {}


def parse_when(value):
    if not isinstance(value, str) or not _WHEN.match(value):
        raise ValueError("invalid start")
    when = datetime.strptime(value, "%Y-%m-%dT%H:%M")
    if when.minute % 15:
        raise ValueError("quarter hours only")
    return when


def fmt(when):
    return when.strftime("%Y-%m-%dT%H:%M")


def template_slots(first_day, days):
    """Synthetic plan occurrences for [first_day, first_day + days)."""
    slots = []
    for offset in range(days):
        day = first_day + timedelta(days=offset)
        year, week, weekday = day.isocalendar()
        for index, (wd, hhmm, minutes, kind, equipment, title, assigned) in enumerate(TEMPLATE):
            if wd != weekday - 1:
                continue
            start = datetime.combine(day, datetime.strptime(hhmm, "%H:%M").time())
            slots.append({"id": f"PLAN-{year}W{week:02d}-{index:02d}", "kind": kind, "equipment_id": equipment,
                          "title": title, "start": fmt(start), "minutes": minutes,
                          "technician": TECHNICIAN if assigned else None, "state": "planned",
                          "origin": "synthetic_plan", "version": 0, "history": []})
    return slots


def template_slot(slot_id):
    m = re.match(r"^PLAN-(\d{4})W(\d{2})-(\d{2})$", slot_id or "")
    if not m:
        return None
    year, week, index = (int(x) for x in m.groups())
    if index >= len(TEMPLATE):
        return None
    try:
        monday = date.fromisocalendar(year, week, 1)
    except ValueError:
        return None
    day = monday + timedelta(days=TEMPLATE[index][0])
    return next((s for s in template_slots(day, 1) if s["id"] == slot_id), None)


def apply(slot, event):
    data = event["data"]
    slot = dict(slot)
    if event["action"] == "create":
        slot = {"id": event["slot_id"], "kind": data["kind"], "equipment_id": data.get("equipment_id"),
                "title": data["title"], "start": data["start"], "minutes": data["minutes"],
                "technician": data.get("technician"), "state": "planned",
                "origin": data.get("origin", "human"), "version": 0, "history": []}
        for key in ("proposal_id", "basis", "parts", "dossier_id"):
            if data.get(key) is not None:
                slot[key] = data[key]
    elif event["action"] == "absence":
        slot = {"id": event["slot_id"], "kind": ABSENCE, "equipment_id": None, "title": "Indisponibilité",
                "start": data["start"], "minutes": data["minutes"], "technician": data["technician"],
                "state": "planned", "origin": "human", "version": 0, "history": []}
    elif event["action"] == "reschedule":
        slot.update(start=data["start"], minutes=data["minutes"])
    elif event["action"] == "assign":
        slot["technician"] = data.get("technician")
    elif event["action"] == "start":
        slot["state"] = "in_progress"
    elif event["action"] == "complete":
        slot["state"] = "done"
        slot["note"] = data.get("note", "")
    elif event["action"] == "cancel":
        slot["state"] = "cancelled"
        slot["reason"] = data.get("reason", "")
    slot["version"] = slot.get("version", 0) + 1
    slot["history"] = slot.get("history", []) + [{"action": event["action"], "role": event["role"],
                                                   "actor": event["actor"], "timestamp_utc": event["timestamp_utc"],
                                                   "data": {k: v for k, v in data.items() if k != "technician"},
                                                   "technician": data.get("technician")}]
    return slot


def fold(events, first_day=None, days=None):
    """Current slots. With a window, synthetic occurrences in the window are included."""
    slots = {}
    if first_day is not None:
        slots = {s["id"]: s for s in template_slots(first_day, days)}
    for event in events:
        sid = event["slot_id"]
        if sid not in slots:
            if event["action"] in {"create", "absence"}:
                slots[sid] = {}
            else:
                base = template_slot(sid)
                if base is None:
                    continue
                slots[sid] = base
        slots[sid] = apply(slots[sid], event)
    if first_day is not None:
        lo = datetime.combine(first_day, datetime.min.time())
        hi = lo + timedelta(days=days)
        slots = {k: s for k, s in slots.items() if lo <= parse_when(s["start"]) < hi}
    return sorted(slots.values(), key=lambda s: (s["start"], s["id"]))


# --- Authorization ------------------------------------------------------------
def can_view(principal):
    return (principal.active and principal.organisation == "DEMO" and "RAD" in principal.services
            and principal.role in {Role.ADMIN, Role.MANAGER, Role.TECHNICIAN, Role.CLINICAL, Role.OPERATOR,
                                   Role.MIDWIFE, Role.PROCUREMENT})


def visible_slot(principal, slot):
    if slot["kind"] == ABSENCE:
        # Availability is staff data: managers plan with it, a technician sees only their own.
        return principal.role in {Role.ADMIN, Role.MANAGER} or (
            principal.role == Role.TECHNICIAN and slot.get("technician") == principal.identity)
    if principal.role in {Role.ADMIN, Role.MANAGER, Role.TECHNICIAN}:
        return True
    if principal.role == Role.PROCUREMENT:
        return slot["kind"] == "stock"
    device = DEVICE.get(slot.get("equipment_id"))
    if device is None:
        return False
    if principal.role in {Role.CLINICAL, Role.OPERATOR}:
        return device["service"] == "Radiologie"
    if principal.role == Role.MIDWIFE:
        return device["service"] in {"Maternité", "Néonatologie"}
    return False


def allowed_actions(principal, slot):
    if slot["state"] in {"done", "cancelled"}:
        return []
    if slot["kind"] == ABSENCE:
        mine = principal.role == Role.TECHNICIAN and slot.get("technician") == principal.identity
        return ["cancel"] if principal.role == Role.MANAGER or mine else []
    if principal.role == Role.MANAGER:
        return ["reschedule", "assign", "cancel"]
    if principal.role == Role.TECHNICIAN and slot.get("technician") == principal.identity:
        # Start before complete: the trail must show when the work actually began.
        return ["start"] if slot["state"] == "planned" else ["complete"]
    return []


def can_create(principal):
    return principal.role == Role.MANAGER and principal.active and principal.organisation == "DEMO"


def can_see_proposals(principal):
    return principal.active and principal.role in {Role.ADMIN, Role.MANAGER, Role.TECHNICIAN}


# --- AI proposals (computed, never stored until a manager accepts one) ----------
# The "AI" signals are the synthetic replay status and the linear prefix baseline
# forecast already shown on the equipment pages (replay_forecast). They are a
# demonstration index, not a clinical failure probability; a proposal is only a
# suggestion until a biomedical manager validates it.
RULES = (  # (condition, kind, minutes, horizon in working days, title)
    ("status_red", "correctif", 90, 1, "Intervention corrective proposée"),
    ("status_gray", "controle", 30, 1, "Contrôle de réception du signal proposé"),
    ("status_orange", "predictif", 60, 3, "Vérification prédictive proposée"),
    ("forecast_red", "predictif", 60, 3, "Vérification prédictive proposée"),
    ("forecast_orange", "preventif", 60, 5, "Maintenance préventive proposée"),
)
# Planned work that already answers a signal (kind of the slot, within the rule horizon).
COVERS = {"correctif": {"correctif"}, "controle": {"controle", "correctif"},
          "predictif": {"predictif", "correctif"}, "preventif": {"preventif", "predictif", "correctif"}}
PART_FAMILY = {"Respirateur": "Respirateur", "Pompe à perfusion": "Pompe à perfusion",
               "Incubateur": "Incubateur", "Moniteur multiparamétrique": "Moniteur"}


def proposal_id(equipment_id, today):
    year, week, _ = today.isocalendar()
    return f"AIP-{equipment_id}-{year}W{week:02d}"


def _signal(device):
    """First matching rule for one replay row, with the evidence it relies on."""
    status = device.get("status")
    forecast = (device.get("forecast") or [None, None])[-1] or {}
    checks = {"status_red": status == "red", "status_gray": status == "gray",
              "status_orange": status == "orange", "forecast_red": forecast.get("state") == "red",
              "forecast_orange": forecast.get("state") == "orange"}
    for rule in RULES:
        if checks[rule[0]]:
            basis = {"rule": rule[0], "source": "synthetic_replay_not_live", "status": status,
                     "value": device.get("value"), "forecast_index": forecast.get("index"),
                     "forecast_state": forecast.get("state"), "method": forecast.get("method", "linear_prefix_baseline"),
                     "clinical_failure_probability": None}
            return rule, basis
    return None, None


def _working_days(today, count, now=None, minutes=0):
    """`count` working days from today. Today counts only if the slot still fits
    before the end of the bookable window (late in the evening it starts tomorrow)."""
    day, out = today, []
    if now is not None and now.date() == today and _earliest_today(now) + minutes > DAY_END:
        day = today + timedelta(days=1)
    while len(out) < count and (day - today).days < PROPOSAL_DAYS:
        if day.weekday() < 5:
            out.append(day)
        day += timedelta(days=1)
    return out


def _earliest_today(now):
    """First proposable quarter hour today: at least 15 to 30 minutes from now."""
    return ((now.hour * 60 + now.minute) // 15 + 2) * 15


def _first_fit(events, equipment_id, kind, minutes, days, technicians, now, reserved=()):
    """Earliest quarter hour with a free technician (least booked that day) and a free equipment."""
    for day in days:
        active = fold(events, day, 1) + [r for r in reserved if r["start"][:10] == day.isoformat()]
        load = {t: sum(s["minutes"] for s in active if s.get("technician") == t) for t in technicians}
        begin = DAY_START + 60          # proposals start at 08:00 at the earliest
        if day == now.date():
            begin = max(begin, _earliest_today(now))
        for minute in range(begin, DAY_END - minutes + 1, 15):
            start = fmt(datetime.combine(day, datetime.min.time()) + timedelta(minutes=minute))
            for technician in sorted(technicians, key=lambda t: (load[t], t)):
                candidate = {"id": "", "kind": kind, "equipment_id": equipment_id, "start": start,
                             "minutes": minutes, "technician": technician}
                if not conflicts(active, candidate):
                    return start, technician
    return None, None


def proposals(devices, events, technicians, now, stock=None):
    """Suggested slots for the replay rows visible to the caller.

    `devices` are rows of equipment_monitor.replay (already filtered by role),
    `stock` the inventory items the caller may read (or None). A device that
    already has matching planned work within the rule horizon (COVERS), or whose
    proposal was accepted or dismissed this week, gets no new proposal (reported
    in `covered`).
    """
    today = now.date()
    dismissed = {e["slot_id"] for e in events if e["action"] == "dismiss_proposal"}
    accepted = {e["data"].get("proposal_id") for e in events if e["action"] == "create"}
    out, covered, reserved = [], [], []
    # Most urgent signals first, so they get the earliest free slots.
    devices = sorted(devices, key=lambda d: ([r[0] for r in RULES].index(_signal(d)[0][0]) if _signal(d)[0] else 99, d["id"]))
    for device in devices:
        rule, basis = _signal(device)
        if rule is None:
            continue
        pid = proposal_id(device["id"], today)
        _, kind, minutes, horizon, title = rule
        days = _working_days(today, horizon, now, minutes)
        window = fold(events, today, (days[-1] - today).days + 1) if days else []
        planned = next((s for s in window if s.get("equipment_id") == device["id"] and s["state"] in {"planned", "in_progress"}
                        and s["kind"] in COVERS[kind] and parse_when(s["start"]) + timedelta(minutes=s["minutes"]) > now), None)
        if pid in dismissed or pid in accepted or planned is not None:
            covered.append({"proposal_id": pid, "equipment_id": device["id"],
                            "reason": "dismissed" if pid in dismissed else "accepted" if pid in accepted else "already_planned",
                            "slot_id": planned["id"] if planned is not None else None})
            continue
        start, technician = _first_fit(events, device["id"], kind, minutes, days, technicians, now, reserved)
        if start is not None:
            reserved.append({"id": pid, "kind": kind, "equipment_id": device["id"], "start": start,
                             "minutes": minutes, "technician": technician, "state": "planned"})
        family = PART_FAMILY.get(device.get("family"))
        parts = []
        if stock is not None and family and kind in {"correctif", "predictif", "preventif"}:
            for item in stock:
                if item.get("family") == family and item.get("quantity") is not None:
                    parts.append({"sku": item["sku"], "label": item["label"], "quantity": item["quantity"],
                                  "minimum": item["minimum"], "available": item["quantity"] >= 1,
                                  "below_minimum": item["quantity"] <= item["minimum"]})
        out.append({"id": pid, "origin": "ai_proposal", "kind": kind, "equipment_id": device["id"],
                    "title": title, "start": start, "minutes": minutes, "technician": technician,
                    "no_capacity": start is None, "basis": basis, "parts": parts,
                    "priority": [r[0] for r in RULES].index(rule[0])})
    out.sort(key=lambda p: (p["priority"], p["equipment_id"]))
    return out, covered


# --- Reminders and delays -----------------------------------------------------
def alerts(slots, now):
    """Reminder before planned work and delay alerts, from the folded slots.

    Delays are raised for recorded work (human, accepted AI proposal, or a demo slot
    someone acted on); untouched fictional demo slots only get the 24 h reminder."""
    out = []
    for slot in slots:
        if slot["kind"] == ABSENCE or slot["state"] in {"done", "cancelled"}:
            continue
        start = parse_when(slot["start"])
        end = start + timedelta(minutes=slot["minutes"])
        # An untouched slot of the fictional weekly plan only gets reminders: flagging every
        # past demo slot as late would bury the delays of work people actually recorded.
        fictional = slot.get("origin") == "synthetic_plan" and not slot.get("version")
        if fictional and start <= now:
            continue
        if slot["state"] == "planned" and start <= now:
            kind = "late_start"
        elif slot["state"] == "in_progress" and end <= now:
            kind = "overdue"
        elif slot["state"] == "planned" and start - timedelta(hours=REMINDER_HOURS) <= now:
            kind = "reminder"
        else:
            continue
        out.append({"slot_id": slot["id"], "type": kind, "start": slot["start"], "minutes": slot["minutes"],
                    "title": slot["title"], "equipment_id": slot.get("equipment_id"), "kind": slot["kind"],
                    "technician": slot.get("technician")})
    order = {"overdue": 0, "late_start": 1, "reminder": 2}
    out.sort(key=lambda a: (order[a["type"]], a["start"]))
    return out


# --- Validation -----------------------------------------------------------------
def clean_text(value, low, high, field):
    if not isinstance(value, str):
        raise ValueError("invalid " + field)
    text = " ".join(value.split())
    if not low <= len(text) <= high or any(ord(c) < 32 for c in text):
        raise ValueError("invalid " + field)
    return text


def check_window(start, minutes, today):
    if not isinstance(minutes, int) or isinstance(minutes, bool) or not 15 <= minutes <= 480 or minutes % 15:
        raise ValueError("invalid duration")
    begin = start.hour * 60 + start.minute
    if begin < DAY_START or begin + minutes > DAY_END:
        raise ValueError("outside working hours")
    if not today - timedelta(days=30) <= start.date() <= today + timedelta(days=365):
        raise ValueError("outside planning horizon")


def overlaps(a_start, a_minutes, b_start, b_minutes):
    a0, b0 = parse_when(a_start), parse_when(b_start)
    return a0 < b0 + timedelta(minutes=b_minutes) and b0 < a0 + timedelta(minutes=a_minutes)


def conflicts(slots, candidate):
    """Active slots booking the same technician or the same equipment at the same time."""
    found = []
    for other in slots:
        if other["id"] == candidate["id"] or other["state"] in {"done", "cancelled"}:
            continue
        if not overlaps(candidate["start"], candidate["minutes"], other["start"], other["minutes"]):
            continue
        if candidate.get("technician") and other.get("technician") == candidate["technician"]:
            reason = "absence" if ABSENCE in (other["kind"], candidate.get("kind")) else "technician"
            found.append({"slot_id": other["id"], "reason": reason, "start": other["start"]})
        elif (candidate.get("equipment_id") and other.get("equipment_id") == candidate["equipment_id"]
              and ABSENCE not in (other["kind"], candidate.get("kind"))):
            found.append({"slot_id": other["id"], "reason": "equipment", "start": other["start"]})
    return found


def new_event(principal, slot_id, action, data):
    return {"event_id": str(uuid4()), "slot_id": slot_id, "action": action, "role": principal.role.value,
            "actor": principal.identity, "timestamp_utc": datetime.now(timezone.utc).isoformat(), "data": data}


def _dossier(request, context):
    dossier = request.get("dossier_id")
    if dossier is None:
        return None
    if not isinstance(dossier, str) or dossier not in (context or {}).get("dossiers", ()):
        raise ValueError("invalid dossier")
    return dossier


def decide(principal, events, request, technicians, today=None, context=None):
    """Validate one human decision against the current log; return the event to append.

    `request` comes from the API (already JSON-decoded, untrusted). `technicians`
    is the set of active technician identities. `context` carries what the
    server knows about the caller: `now` (local time), `devices` (replay rows
    the caller may see), `stock` (inventory items or None) and `dossiers`
    (intervention files the caller may see). Raises PermissionError,
    ValueError (invalid input), PlanningConflict (stale version or double booking).
    """
    today = today or date.today()
    context = context or {}
    action = request.get("action")
    if action not in ACTIONS:
        raise ValueError("invalid action")
    if action in {"accept_proposal", "dismiss_proposal"}:
        if not can_create(principal):
            raise PermissionError("operation_denied")
        pid = request.get("proposal_id")
        if not isinstance(pid, str) or not _PROPOSAL.match(pid):
            raise ValueError("invalid proposal")
        now = context.get("now") or datetime.combine(today, datetime.min.time())
        current, _ = proposals(context.get("devices", ()), events, technicians, now, context.get("stock"))
        proposal = next((p for p in current if p["id"] == pid), None)
        if proposal is None:
            # Signal gone, already handled or dismissed: the manager must reload.
            raise PlanningConflict("proposal_unavailable", {"proposal_id": pid})
        if action == "dismiss_proposal":
            return new_event(principal, pid, "dismiss_proposal",
                             {"reason": clean_text(request.get("reason"), 3, 200, "reason"),
                              "equipment_id": proposal["equipment_id"], "basis": proposal["basis"]})
        start = parse_when(request["start"]) if request.get("start") is not None else (
            parse_when(proposal["start"]) if proposal["start"] else None)
        if start is None:
            raise ValueError("no free slot")
        technician = request.get("technician", proposal["technician"])
        if technician is not None and technician not in technicians:
            raise ValueError("invalid technician")
        check_window(start, proposal["minutes"], today)
        data = {"kind": proposal["kind"], "equipment_id": proposal["equipment_id"], "title": proposal["title"],
                "start": fmt(start), "minutes": proposal["minutes"], "technician": technician,
                "origin": "ai_accepted", "proposal_id": pid, "basis": proposal["basis"],
                "parts": [p["sku"] for p in proposal["parts"]], "dossier_id": _dossier(request, context)}
        slot_id = "SLOT-" + uuid4().hex[:12]
        clash = conflicts(fold(events, start.date(), 1), dict(data, id=slot_id, state="planned"))
        if clash:
            raise PlanningConflict("planning_conflict", {"conflicts": clash})
        return new_event(principal, slot_id, "create", data)
    if action == "absence":
        technician = request.get("technician")
        if principal.role == Role.TECHNICIAN and technician is None:
            technician = principal.identity
        if not principal.active or not (principal.role == Role.MANAGER or
                                        (principal.role == Role.TECHNICIAN and technician == principal.identity)):
            raise PermissionError("operation_denied")
        if technician not in technicians:
            raise ValueError("invalid technician")
        start = parse_when(request.get("start"))
        minutes = request.get("minutes")
        check_window(start, minutes, today)
        data = {"technician": technician, "start": fmt(start), "minutes": minutes}
        slot_id = "ABS-" + uuid4().hex[:12]
        clash = conflicts(fold(events, start.date(), 1), dict(data, id=slot_id, kind=ABSENCE, state="planned"))
        if clash:
            raise PlanningConflict("planning_conflict", {"conflicts": clash})
        return new_event(principal, slot_id, "absence", data)
    if action == "create":
        if not can_create(principal):
            raise PermissionError("operation_denied")
        kind = request.get("kind")
        if kind not in KINDS:
            raise ValueError("invalid kind")
        equipment = request.get("equipment_id")
        if equipment is not None and equipment not in DEVICE:
            raise ValueError("invalid equipment")
        if equipment is None and kind not in {"stock", "controle"}:
            raise ValueError("equipment required")
        start = parse_when(request.get("start"))
        minutes = request.get("minutes")
        check_window(start, minutes, today)
        technician = request.get("technician")
        if technician is not None and technician not in technicians:
            raise ValueError("invalid technician")
        data = {"kind": kind, "equipment_id": equipment, "title": clean_text(request.get("title"), 3, 80, "title"),
                "start": fmt(start), "minutes": minutes, "technician": technician}
        dossier = _dossier(request, context)
        if dossier is not None:
            data["dossier_id"] = dossier
        slot_id = "SLOT-" + uuid4().hex[:12]
        candidate = dict(data, id=slot_id, state="planned")
        clash = conflicts(fold(events, start.date(), 1), candidate)
        if clash:
            raise PlanningConflict("planning_conflict", {"conflicts": clash})
        return new_event(principal, slot_id, "create", data)

    slot_id = request.get("slot_id")
    if not isinstance(slot_id, str) or not _ID.match(slot_id):
        raise ValueError("invalid slot")
    current = next((s for s in fold(events) if s["id"] == slot_id), None) or template_slot(slot_id)
    if current is None or not current:
        raise LookupError("unknown slot")
    if not visible_slot(principal, current) or not (principal.role == Role.MANAGER or principal.role == Role.TECHNICIAN):
        raise PermissionError("operation_denied")
    if request.get("expected_version") != current.get("version", 0):
        raise PlanningConflict("stale_state", {"version": current.get("version", 0), "state": current["state"]})
    if action not in allowed_actions(principal, current):
        raise PermissionError("operation_denied")
    data = {}
    if action == "reschedule":
        start = parse_when(request.get("start"))
        minutes = request.get("minutes", current["minutes"])
        check_window(start, minutes, today)
        data = {"start": fmt(start), "minutes": minutes, "previous_start": current["start"]}
        candidate = dict(current, start=data["start"], minutes=minutes)
        clash = conflicts(fold(events, start.date(), 1), candidate)
        if clash:
            raise PlanningConflict("planning_conflict", {"conflicts": clash})
    elif action == "assign":
        technician = request.get("technician")
        if technician is not None and technician not in technicians:
            raise ValueError("invalid technician")
        if technician == current.get("technician"):
            raise ValueError("unchanged technician")
        data = {"technician": technician}
        candidate = dict(current, technician=technician)
        clash = conflicts(fold(events, parse_when(current["start"]).date(), 1), candidate) if technician else []
        if clash:
            raise PlanningConflict("planning_conflict", {"conflicts": clash})
    elif action == "complete":
        note = request.get("note", "")
        data = {"note": clean_text(note, 0, 300, "note") if note else ""}
    elif action == "cancel":
        data = {"reason": clean_text(request.get("reason"), 3, 200, "reason")}
    return new_event(principal, slot_id, action, data)


def dump(event):
    return json.dumps(event["data"], ensure_ascii=False, separators=(",", ":"))


def load(row):
    return {"event_id": row[0], "slot_id": row[1], "action": row[2], "role": row[3], "actor": row[4],
            "timestamp_utc": row[5], "data": json.loads(row[6])}
