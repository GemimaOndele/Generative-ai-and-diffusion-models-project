"""Reference authorization policy for synthetic multi-user MVP.

This module consumes a trusted identity and trusted resource metadata; it is
NOT authentication, a production IAM integration, or an API middleware.
Never construct either object directly from unchecked client input.
"""
from dataclasses import dataclass
from enum import Enum


class Role(str, Enum):
    CLINICAL = "clinical_staff"
    OPERATOR = "operator"
    MIDWIFE = "midwife"
    TECHNICIAN = "biomedical_technician"
    MANAGER = "biomedical_manager"
    FINANCE = "finance"
    PROCUREMENT = "procurement"
    SUPPLIER = "supplier"
    ADMIN = "it_admin"


@dataclass(frozen=True)
class Principal:
    identity: str
    organisation: str
    services: frozenset[str]
    role: Role
    active: bool = True


@dataclass(frozen=True)
class Resource:
    organisation: str
    service: str
    resource_id: str
    kind: str
    state: str
    supplier_identity: str | None = None


# Operations and resource kinds are closed allowlists, not strings from a model.
ROLE_ACTIONS = {
    Role.CLINICAL: {("equipment", "view"), ("incident", "report"), ("incident", "view")},
    Role.OPERATOR: {("equipment", "view"), ("incident", "report"), ("incident", "view")},
    Role.MIDWIFE: {("equipment", "view"), ("incident", "report"), ("incident", "view")},
    Role.TECHNICIAN: {("equipment", "view"), ("incident", "view"), ("incident", "qualify"),
                      ("intervention", "view"), ("intervention", "record")},
    Role.MANAGER: {("equipment", "view"), ("incident", "view"), ("incident", "validate"),
                   ("intervention", "view"), ("replacement", "propose")},
    Role.FINANCE: {("budget", "view"), ("replacement", "financial_approve")},
    Role.PROCUREMENT: {("replacement", "view"), ("replacement", "request_quote"),
                       ("quote", "view")},
    Role.SUPPLIER: {("quote", "view"), ("quote", "submit")},
    Role.ADMIN: {("identity", "manage"), ("configuration", "manage")},
}
ROLE_ACTIONS[Role.OPERATOR].add(('incoming', 'triage'))
ROLE_ACTIONS[Role.TECHNICIAN].add(('intervention', 'recommend_replacement'))
ROLE_ACTIONS[Role.PROCUREMENT].add(('quote', 'order'))
ROLE_ACTIONS[Role.SUPPLIER].add(('purchase', 'ship'))
ROLE_ACTIONS[Role.PROCUREMENT].add(('purchase', 'receive'))
for role in (Role.CLINICAL, Role.MIDWIFE, Role.OPERATOR):
    ROLE_ACTIONS[role].update({("incoming", "view"), ("incoming", "create")})
for role in (Role.PROCUREMENT, Role.SUPPLIER):
    ROLE_ACTIONS[role].add(("purchase", "view"))
ROLE_ACTIONS[Role.FINANCE].update({("quote", "view"), ("purchase", "view")})

ROLE_ACTIONS[Role.OPERATOR].add(('incoming', 'close_first_level'))
# UX-04: the biomedical manager assigns named technicians and closes an
# intervention only after reviewing the recorded work (human validation).
ROLE_ACTIONS[Role.MANAGER].update({('incident', 'assign'), ('intervention', 'assign'),
                                   ('intervention', 'close'), ('intervention', 'reopen')})

STATE_RULES = {
    ('incoming', 'close_first_level'): {'awaiting_triage'},
    ('incoming', 'triage'): {'awaiting_triage'},
    ('intervention', 'recommend_replacement'): {'technically_validated'},
    ('quote', 'order'): {'submitted'},
    ('purchase', 'ship'): {'ordered'},
    ('purchase', 'receive'): {'shipped'},

    ("incident", "qualify"): {"reported"},
    ("incident", "validate"): {"qualified"},
    ("intervention", "record"): {"technically_validated"},
    ("replacement", "propose"): {"technical_review"},
    ("replacement", "financial_approve"): {"technical_approved"},
    ("replacement", "request_quote"): {"financial_approved"},
    ("quote", "submit"): {"requested"},
    ("incident", "assign"): {"reported", "qualified"},
    ("intervention", "assign"): {"technically_validated"},
    ("intervention", "close"): {"recorded"},
    ("intervention", "reopen"): {"recorded"},
}


def allowed(principal: Principal, action: str, resource: Resource) -> bool:
    """Fail closed; caller must resolve identity, assignment and workflow server-side."""
    if not isinstance(principal, Principal) or not isinstance(resource, Resource):
        return False
    if principal.active is not True or not isinstance(principal.role, Role):
        return False
    if not all(isinstance(v, str) and v.strip() for v in
               (principal.identity, principal.organisation, resource.organisation,
                resource.service, resource.resource_id, resource.kind, resource.state, action)):
        return False
    if principal.organisation != resource.organisation or resource.service not in principal.services:
        return False
    pair = (resource.kind, action)
    if pair not in ROLE_ACTIONS.get(principal.role, set()):
        return False
    if principal.role == Role.SUPPLIER and resource.supplier_identity != principal.identity:
        return False
    if pair in STATE_RULES and resource.state not in STATE_RULES[pair]:
        return False
    return True
