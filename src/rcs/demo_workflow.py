"""Local synthetic workflow with server-owned identity/resource state.

No hospital connection, no authentication endpoint, no device actuation or
purchase. A demo controller can bind an already-verified Principal to a call;
identities and state must never come from the request body.
"""
from dataclasses import dataclass, replace
from threading import RLock
from uuid import uuid4
from datetime import datetime, timezone
from .access_policy import Principal, Resource, Role, allowed
from .discussion_media import metadata, encoded, TOTAL_LIMIT
PLANNING_EVENT_LIMIT = 5000

# Each edge is a human-approved business transition; no model may call it.
EDGES = {
    ('incoming', 'close_first_level', 'awaiting_triage'): ('incoming', 'first_level_closed'),
    ('incoming', 'triage', 'awaiting_triage'): ('incident', 'reported'),
    ('intervention', 'recommend_replacement', 'technically_validated'): ('replacement', 'technical_review'),
    ('quote', 'order', 'submitted'): ('purchase', 'ordered'),
    ('purchase', 'ship', 'ordered'): ('purchase', 'shipped'),
    ('purchase', 'receive', 'shipped'): ('purchase', 'received'),

    ("incident", "report", "new"): ("incident", "reported"),
    ("incident", "qualify", "reported"): ("incident", "qualified"),
    ("incident", "validate", "qualified"): ("intervention", "technically_validated"),
    ("intervention", "record", "technically_validated"): ("intervention", "recorded"),
    ("replacement", "propose", "technical_review"): ("replacement", "technical_approved"),
    ("replacement", "financial_approve", "technical_approved"): ("replacement", "financial_approved"),
    ("replacement", "request_quote", "financial_approved"): ("quote", "requested"),
    ("quote", "submit", "requested"): ("quote", "submitted"),
    # UX-04: closure only after the manager reviews the recorded intervention;
    # "reopen" sends it back to the technician with the history preserved.
    ("intervention", "close", "recorded"): ("intervention", "closed"),
    ("intervention", "reopen", "recorded"): ("intervention", "technically_validated"),
}

# Technician actions reserved to the named assignee once a dossier is assigned.
ASSIGNEE_ACTIONS = frozenset({"qualify", "record", "recommend_replacement"})


class AssignmentUnavailable(RuntimeError):
    """The persistent store has no assignment table yet (migration not applied)."""


def assignee_blocks(principal, action, assignee):
    return action in ASSIGNEE_ACTIONS and assignee is not None and principal.identity != assignee


def check_assign(principal, resource, assignee_identity, current, expected_state):
    if resource is None:
        raise PermissionError("operation denied")
    check_expected_state(principal, "assign", resource, expected_state)
    if not allowed(principal, "assign", resource):
        raise PermissionError("operation denied")
    if not isinstance(assignee_identity, str) or not 1 <= len(assignee_identity) <= 80:
        raise ValueError("invalid assignee")
    if assignee_identity == current:
        raise ValueError("already assigned")
    return "reassign" if current else "assign"


@dataclass(frozen=True)
class Event:
    trace_id: str
    resource_id: str
    role: str
    action: str
    before: str
    after: str
    timestamp_utc: str

def new_ticket(principal):
    resource = Resource("DEMO", "RAD", "TICKET-" + uuid4().hex, "incoming",
                        "awaiting_triage", "DEMO-SUPPLIER")
    if not allowed(principal, "create", resource):
        raise PermissionError("operation denied")
    event = Event(str(uuid4()), resource.resource_id, principal.role.value,
                  "create", "new", resource.state, datetime.now(timezone.utc).isoformat())
    return resource, event


def may_view_ticket_photo(principal, resource, author):
    if not principal.active or principal.organisation != resource.organisation or resource.service not in principal.services:
        return False
    if principal.identity == author:
        return True
    if principal.role == Role.OPERATOR:
        return resource.kind in {"incoming", "incident"}
    return principal.role in {Role.TECHNICIAN, Role.MANAGER} and resource.kind in {"incident", "intervention"}


def validate_quote_amount(action, amount):
    if amount is not None and (action != "submit" or type(amount) is not int or not 1 <= amount <= 100_000_000):
        raise ValueError("invalid quote amount")


def may_view_quote(principal, resource):
    return principal.role in {Role.FINANCE, Role.PROCUREMENT, Role.SUPPLIER} and allowed(principal, "view", resource)


def discussion_channel(principal, resource):
    if resource is None or principal.role == Role.ADMIN:
        return None
    if not (allowed(principal, "view", resource) or any(
        kind == resource.kind and state == resource.state and allowed(principal, action, resource)
        for kind, action, state in EDGES
    )):
        return None
    if principal.role in {Role.FINANCE, Role.PROCUREMENT, Role.SUPPLIER}:
        return "achats" if resource.kind in {"replacement", "quote", "purchase"} else None
    return "biomedical"


HISTORY_LIMIT = 20


def history_row(event, assignee=None):
    """Audit entry shown to a principal who may already see the dossier.

    Role labels only: no actor identity, token, photo, observation or quote
    amount. Assignment rows carry the internal assignee identity, which the API
    replaces with a display name before answering.
    """
    row = {"trace_id": event.trace_id, "action": event.action, "before": event.before,
           "after": event.after, "role": event.role, "timestamp_utc": event.timestamp_utc}
    if assignee is not None:
        row["assignee_identity"] = assignee
    return row


# Kind a dossier had before each transition (every action name is unique in EDGES).
SOURCE_KIND = {action: kind for (kind, action, _state) in EDGES}
assert len(SOURCE_KIND) == len(EDGES), "EDGES action names must stay unique"


def visible_to(principal, resource):
    """Same rule as the dossier list: an allowed action from the current state, or the view right."""
    return allowed(principal, "view", resource) or any(
        kind == resource.kind and state == resource.state and allowed(principal, action, resource)
        for kind, action, state in EDGES)


def scoped_history(principal, resource, events, assignees=None):
    """Audit rows of one dossier that this principal may read (decision of 15/12/2026).

    The full log is kept for traceability; a reader only sees the events that took the
    dossier into, out of, or within their scope (the dossier, in the kind and state
    just before or just after the event, was visible to them). A newly authorized role
    (supplier, finance...) therefore starts at the event that brought the dossier into
    its scope, and earlier internal stages stay hidden.
    The caller must already have checked that the dossier itself is visible: losing
    access to the dossier removes its whole history. `events` is chronological; the
    kind is rebuilt backwards from the current one, so a bounded window is enough.
    `assignees` maps an assignment event's trace id to the internal assignee identity.
    """
    rows, kind = [], resource.kind
    for event in reversed(events):
        before = SOURCE_KIND.get(event.action, kind)
        if (visible_to(principal, replace(resource, kind=kind, state=event.after))
                or visible_to(principal, replace(resource, kind=before, state=event.before))):
            rows.append(history_row(event, (assignees or {}).get(event.trace_id)))
        kind = before
    rows.reverse()
    return rows


class StaleState(PermissionError):
    """The dossier changed since the client displayed it; nothing was written."""


def check_expected_state(principal, action, resource, expected_state):
    """Refuse an action sent from an outdated screen, without leaking scope.

    Only a principal who may view the dossier, or who could have taken this
    action on it in the state they displayed, learns that the state changed;
    everyone else gets the ordinary denial.
    """
    if expected_state is None or expected_state == resource.state:
        return
    if allowed(principal, "view", resource) or allowed(principal, action, replace(resource, state=expected_state)):
        raise StaleState("dossier changed")


def dossier_message(principal, text):
    if (not isinstance(text, str) or not 1 <= len(text.strip()) <= 1000 or len(text) > 1000 or
            any(ord(c) < 32 and c not in "\r\n\t" for c in text)):
        raise ValueError("invalid message")
    return {"id": uuid4().hex, "role": principal.role.value, "text": text.strip(),
            "timestamp_utc": datetime.now(timezone.utc).isoformat()}


class DemoWorkflow:
    """Isolated in-memory synthetic data. Not persistent and not a clinical workflow."""
    def __init__(self):
        self._lock = RLock()
        self._resources = {
            "DEMO-INCIDENT": Resource("DEMO", "RAD", "DEMO-INCIDENT", "incident", "new"),
            "DEMO-REPLACEMENT": Resource("DEMO", "RAD", "DEMO-REPLACEMENT", "replacement", "technical_review", "DEMO-SUPPLIER"),
        }
        self._events = []
        self._photos = {}
        self._observations = {}
        self._quotes = {}
        self._messages = {}
        self._message_media = {}
        self._assistant_feedback = {}
        self._assignments = {}
        self._planning = []

    # Planning (append-only decisions; see maintenance_planning).
    def planning_events(self):
        with self._lock:
            return list(self._planning)

    def planning_decide(self, decide):
        with self._lock:
            event = decide(list(self._planning))
            if len(self._planning) >= PLANNING_EVENT_LIMIT:
                raise OverflowError("planning limit")
            self._planning.append(event)
            return event

    def _assignee(self, resource_id):
        rows = self._assignments.get(resource_id)
        return rows[-1][1] if rows else None

    def assign(self, principal, resource_id, assignee_identity, expected_state=None):
        with self._lock:
            resource = self._resources.get(resource_id)
            action = check_assign(principal, resource, assignee_identity, self._assignee(resource_id), expected_state)
            event = Event(str(uuid4()), resource_id, principal.role.value, action,
                          resource.state, resource.state, datetime.now(timezone.utc).isoformat())
            self._assignments.setdefault(resource_id, []).append((event.trace_id, assignee_identity))
            self._events.append(event)
            return event

    def create_ticket(self, principal, photo=None, observation=None):
        with self._lock:
            resource, event = new_ticket(principal)
            if len(self._resources) >= 102:
                raise OverflowError("ticket limit")
            self._resources[resource.resource_id] = resource
            self._events.append(event)
            if photo is not None:
                self._photos[resource.resource_id] = (principal.identity, photo)
            if observation:
                self._observations[resource.resource_id] = (principal.identity, observation)
            return event

    def ticket_observation(self, principal, resource_id):
        with self._lock:
            entry = self._observations.get(resource_id)
            if entry is None or not may_view_ticket_photo(principal, self._resources[resource_id], entry[0]):
                raise PermissionError("operation denied")
            return dict(entry[1])

    def ticket_photo(self, principal, resource_id):
        with self._lock:
            entry = self._photos.get(resource_id)
            if entry is None or not may_view_ticket_photo(principal, self._resources[resource_id], entry[0]):
                raise PermissionError("operation denied")
            return entry[1]

    def discussion(self, principal, resource_id, text=None, attachment=None):
        with self._lock:
            channel = discussion_channel(principal, self._resources.get(resource_id))
            if channel is None:
                raise PermissionError("operation denied")
            key = (resource_id, channel)
            rows = self._messages.get(key, [])
            if text is not None:
                if len(rows) >= 100:
                    raise OverflowError("message limit")
                message=dossier_message(principal,text)
                if attachment is not None:
                    mime,raw=attachment
                    if sum(len(v[1]) for v in self._message_media.values())+len(raw)>TOTAL_LIMIT:
                        raise OverflowError("media quota")
                    self._message_media[message["id"]]=(mime,raw)
                    message["media"]=metadata(mime,raw)
                rows.append(message)
                self._messages[key] = rows
            return {"channel": channel, "messages": [dict(row) for row in rows]}

    def discussion_media(self,principal,resource_id,message_id):
        with self._lock:
            channel=discussion_channel(principal,self._resources.get(resource_id))
            if channel is None or not any(r["id"]==message_id for r in self._messages.get((resource_id,channel),[])) or message_id not in self._message_media:
                raise PermissionError("operation denied")
            return encoded(*self._message_media[message_id])

    def advance(self, principal: Principal, resource_id: str, action: str, quote_cents=None,
                expected_state=None):
        validate_quote_amount(action, quote_cents)
        with self._lock:
            resource = self._resources.get(resource_id)
            if resource is None:
                raise PermissionError("operation denied")
            check_expected_state(principal, action, resource, expected_state)
            if not allowed(principal, action, resource) or assignee_blocks(principal, action, self._assignee(resource_id)):
                raise PermissionError("operation denied")
            edge = EDGES.get((resource.kind, action, resource.state))
            if edge is None:
                raise PermissionError("transition denied")
            kind, state = edge
            updated = replace(resource, kind=kind, state=state)
            event = Event(str(uuid4()), resource_id, principal.role.value, action,
                          resource.state, state, datetime.now(timezone.utc).isoformat())
            self._resources[resource_id] = updated
            if quote_cents is not None:
                self._quotes[resource_id] = quote_cents
            self._events.append(event)
            return event

    def snapshot(self, principal: Principal):
        """Return only resources viewable under the current role and scope."""
        with self._lock:
            return tuple(r for r in self._resources.values() if allowed(principal, "view", r))

    def task_view(self, principal: Principal):
        """Project server-owned state and permitted next actions, without exposing other scopes."""
        with self._lock:
            rows = []
            events = {}
            assigned = {trace: who for rows in self._assignments.values() for trace, who in rows}
            for event in self._events:
                events.setdefault(event.resource_id, []).append(event)
            for resource in self._resources.values():
                assignee = self._assignee(resource.resource_id)
                actions = sorted(action for (kind, action, state) in EDGES
                                 if kind == resource.kind and state == resource.state
                                 and allowed(principal, action, resource)
                                 and not assignee_blocks(principal, action, assignee))
                if allowed(principal, "assign", resource):
                    actions = sorted(actions + ["assign"])
                if actions or allowed(principal, "view", resource):
                    rows.append({"resource_id": resource.resource_id, "kind": resource.kind,
                                 "state": resource.state, "actions": actions,
                                 "history": scoped_history(principal, resource,
                                                           events.get(resource.resource_id, [])[-HISTORY_LIMIT:],
                                                           assigned),
                                 "assignee_identity": assignee,
                                 **({"has_photo": True} if resource.resource_id in self._photos and
                                    may_view_ticket_photo(principal, resource, self._photos[resource.resource_id][0]) else {}),
                                 **({"has_observation": True} if resource.resource_id in self._observations and
                                    may_view_ticket_photo(principal, resource, self._observations[resource.resource_id][0]) else {}),
                                 **({"quote_cents": self._quotes[resource.resource_id]} if resource.resource_id in self._quotes and
                                    may_view_quote(principal, resource) else {})})
            return rows

    def record_assistant_feedback(self, receipt, role, model, rating, timestamp):
        with self._lock:
            if len(self._assistant_feedback) >= 5000 or receipt in self._assistant_feedback:
                raise OverflowError('feedback limit or duplicate')
            self._assistant_feedback[receipt] = (role, model, rating, timestamp)

    def assistant_feedback_summary(self):
        """Aggregate ratings only; no prompts, identifiers or patient data."""
        with self._lock:
            models = {}
            for _, model, rating, _ in self._assistant_feedback.values():
                row = models.setdefault(model, {"helpful": 0, "unhelpful": 0})
                row[rating] += 1
            return models

    def event_count(self):
        """Aggregate for local test/diagnostic only; not a public endpoint."""
        with self._lock:
            return len(self._events)
