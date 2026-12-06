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
}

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


class DemoWorkflow:
    """Isolated in-memory synthetic data. Not persistent and not a clinical workflow."""
    def __init__(self):
        self._lock = RLock()
        self._resources = {
            "DEMO-INCIDENT": Resource("DEMO", "RAD", "DEMO-INCIDENT", "incident", "new"),
            "DEMO-REPLACEMENT": Resource("DEMO", "RAD", "DEMO-REPLACEMENT", "replacement", "technical_review", "DEMO-SUPPLIER"),
        }
        self._events = []

    def create_ticket(self, principal):
        with self._lock:
            resource, event = new_ticket(principal)
            if len(self._resources) >= 102:
                raise OverflowError("ticket limit")
            self._resources[resource.resource_id] = resource
            self._events.append(event)
            return event

    def advance(self, principal: Principal, resource_id: str, action: str):
        with self._lock:
            resource = self._resources.get(resource_id)
            if resource is None or not allowed(principal, action, resource):
                raise PermissionError("operation denied")
            edge = EDGES.get((resource.kind, action, resource.state))
            if edge is None:
                raise PermissionError("transition denied")
            kind, state = edge
            updated = replace(resource, kind=kind, state=state)
            event = Event(str(uuid4()), resource_id, principal.role.value, action,
                          resource.state, state, datetime.now(timezone.utc).isoformat())
            self._resources[resource_id] = updated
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
            for resource in self._resources.values():
                actions = sorted(action for (kind, action, state) in EDGES
                                 if kind == resource.kind and state == resource.state
                                 and allowed(principal, action, resource))
                if actions or allowed(principal, "view", resource):
                    rows.append({"resource_id": resource.resource_id, "kind": resource.kind,
                                 "state": resource.state, "actions": actions})
            return rows

    def event_count(self):
        """Aggregate for local test/diagnostic only; not a public endpoint."""
        with self._lock:
            return len(self._events)
