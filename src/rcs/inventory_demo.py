"""Transactional inventory and purchasing sandbox; no real supplier or payment.

All catalog values are explicit fictional fixtures. The existing maintenance
workflow remains independent. No machine is controlled by this module.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import os
import tempfile
from threading import RLock
from uuid import uuid4

from .access_policy import Role

ITEMS = (
    ("P-001", "Filtre de respirateur (exemple)", "Respirateur", 8, 10, 20, 1.0, 3500),
    ("P-002", "Accessoire de pompe (exemple)", "Pompe à perfusion", 4, 6, 15, 0.5, 5500),
    ("P-003", "Kit d'entretien (exemple)", "Incubateur", 12, 4, 12, 0.2, 12000),
    ("P-004", "Accessoire de moniteur (exemple)", "Moniteur", 5, 5, 15, 0.4, 8000),
    ("E-001", "Équipement de remplacement (exemple)", "Parc biomédical", 1, 2, 3, 0.05, 250000),
    ("S-001", "Prestation de maintenance (exemple)", "Service", None, None, None, None, 30000),
)
READ_ROLES = {Role.ADMIN, Role.MANAGER, Role.TECHNICIAN, Role.FINANCE, Role.PROCUREMENT}

class Inventory:
    def __init__(self, path=None):
        self.lock = RLock()
        self.path = str(Path(path)) if path is not None else ":memory:"
        self.persistence = "local_sqlite" if path is not None else "memory"
        self.db = sqlite3.connect(self.path, check_same_thread=False, timeout=5)
        self.db.row_factory = sqlite3.Row
        if path is not None:
            Path(path).chmod(0o600)
        self.db.execute("PRAGMA foreign_keys=ON")
        with self.db:
            self.db.executescript("""
            CREATE TABLE IF NOT EXISTS stock_item (
              sku TEXT PRIMARY KEY, label TEXT NOT NULL, family TEXT NOT NULL,
              quantity INTEGER CHECK(quantity IS NULL OR quantity>=0),
              minimum INTEGER, target INTEGER, daily_use REAL, unit_cents INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS stock_request (
              id TEXT PRIMARY KEY, state TEXT NOT NULL, total_cents INTEGER NOT NULL,
              created_utc TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS stock_line (
              request_id TEXT REFERENCES stock_request(id), sku TEXT REFERENCES stock_item(sku),
              quantity INTEGER NOT NULL CHECK(quantity BETWEEN 1 AND 100),
              unit_cents INTEGER NOT NULL, PRIMARY KEY(request_id, sku)
            );
            CREATE TABLE IF NOT EXISTS stock_event (
              id TEXT PRIMARY KEY, request_id TEXT REFERENCES stock_request(id),
              action TEXT NOT NULL, role TEXT NOT NULL, utc TEXT NOT NULL
            );
            """)
            self.db.executemany("INSERT OR IGNORE INTO stock_item VALUES(?,?,?,?,?,?,?,?)", ITEMS)

    @contextmanager
    def _connection(self):
        with self.lock, self.db:
            yield self.db

    @staticmethod
    def guard(principal, roles=READ_ROLES):
        if (not principal.active or principal.organisation != "DEMO"
                or "RAD" not in principal.services or principal.role not in roles):
            raise PermissionError("operation denied")

    def snapshot(self, principal):
        self.guard(principal)
        with self._connection() as db:
            items = [dict(r) for r in db.execute("SELECT * FROM stock_item ORDER BY sku")]
            for item in items:
                q = item["quantity"]
                item["reorder_quantity"] = None if q is None else max(0,item["target"]-q) if q <= item["minimum"] else 0
                item["estimated_days"] = None if q is None or not item["daily_use"] else round(q/item["daily_use"],1)
            requests = [dict(r) for r in db.execute("SELECT * FROM stock_request ORDER BY created_utc DESC")]
            for item in requests:
                item["lines"] = [dict(r) for r in db.execute("SELECT sku,quantity,unit_cents FROM stock_line WHERE request_id=? ORDER BY sku",(item["id"],))]
            events = [dict(r) for r in db.execute("SELECT request_id,action,role,utc FROM stock_event ORDER BY rowid DESC LIMIT 50")]
        return {"scope":"synthetic_inventory_demo","items":items,"requests":requests,"events":events,
                "persistence":self.persistence,
                "payment":"not_connected","supplier":"Fournisseur fictif · catalogue de test"}

    def submit(self, principal, lines):
        self.guard(principal,{Role.PROCUREMENT})
        if not isinstance(lines,list) or not 1<=len(lines)<=len(ITEMS):
            raise ValueError("invalid cart")
        selected={}
        for line in lines:
            if not isinstance(line,dict) or set(line)!={"sku","quantity"}:
                raise ValueError("invalid line")
            sku,qty=line["sku"],line["quantity"]
            if not isinstance(sku,str) or sku in selected or type(qty) is not int or not 1<=qty<=100:
                raise ValueError("invalid line")
            selected[sku]=qty
        with self._connection() as db:
            if db.execute("SELECT COUNT(*) FROM stock_request").fetchone()[0]>=100:
                raise OverflowError("request limit")
            prices={r["sku"]:r["unit_cents"] for r in db.execute("SELECT sku,unit_cents FROM stock_item")}
            if any(sku not in prices for sku in selected):
                raise ValueError("invalid sku")
            ident="ACH-"+uuid4().hex[:12].upper()
            utc=datetime.now(timezone.utc).isoformat()
            total=sum(prices[sku]*qty for sku,qty in selected.items())
            db.execute("INSERT INTO stock_request VALUES(?,?,?,?)",(ident,"submitted",total,utc))
            db.executemany("INSERT INTO stock_line VALUES(?,?,?,?)",[(ident,sku,qty,prices[sku]) for sku,qty in selected.items()])
            db.execute("INSERT INTO stock_event(id,request_id,action,role,utc) VALUES(?,?,?,?,?)",(uuid4().hex,ident,"submit",principal.role.value,utc))
        return {"id":ident,"state":"submitted","total_cents":total,"payment":"not_connected"}

    def advance(self, principal, ident, action):
        self.guard(principal)
        transitions = {"approve":(Role.FINANCE,"submitted","approved"),
                       "reject":(Role.FINANCE,"submitted","rejected"),
                       "order":(Role.PROCUREMENT,"approved","ordered"),
                       "receive":(Role.PROCUREMENT,"ordered","received")}
        if not isinstance(ident,str) or not isinstance(action,str) or action not in transitions:
            raise ValueError("invalid action")
        role,before,after=transitions[action]
        self.guard(principal,{role})
        with self._connection() as db:
            row=db.execute("SELECT state FROM stock_request WHERE id=?",(ident,)).fetchone()
            if row is None or row["state"]!=before:
                raise ValueError("invalid transition")
            db.execute("UPDATE stock_request SET state=? WHERE id=?",(after,ident))
            if action=="receive":
                for line in db.execute("SELECT sku,quantity FROM stock_line WHERE request_id=?",(ident,)).fetchall():
                    db.execute("UPDATE stock_item SET quantity=quantity+? WHERE sku=? AND quantity IS NOT NULL",(line["quantity"],line["sku"]))
            db.execute("INSERT INTO stock_event(id,request_id,action,role,utc) VALUES(?,?,?,?,?)",(uuid4().hex,ident,action,principal.role.value,datetime.now(timezone.utc).isoformat()))
        return {"id":ident,"state":after,"payment":"not_connected"}


def seed_demo_inventory(path):
    """Populate a new, explicit local demo database, never an existing inventory.

    All orders are fictitious and use the same validated purchase transitions
    as the UI. Publish only after successful creation, without replacing a file.
    No Stripe call, hosted database, patient data or real supplier is involved.
    """
    from .access_policy import Principal

    target = Path(path)
    if target.parent.is_symlink() or not target.parent.is_dir():
        raise ValueError("dedicated local demo directory required")
    if target.exists() or target.is_symlink():
        raise FileExistsError("existing demo inventory preserved")
    buyer = Principal("DEMO-seed-procurement", "DEMO", frozenset({"RAD"}), Role.PROCUREMENT)
    finance = Principal("DEMO-seed-finance", "DEMO", frozenset({"RAD"}), Role.FINANCE)
    fixtures = (
        ([{"sku": "P-001", "quantity": 2}], ()),
        ([{"sku": "P-002", "quantity": 3}], ("approve",)),
        ([{"sku": "P-003", "quantity": 2}], ("approve", "order")),
        ([{"sku": "P-001", "quantity": 12}, {"sku": "P-004", "quantity": 2}],
         ("approve", "order", "receive")),
        ([{"sku": "E-001", "quantity": 1}], ("reject",)),
    )
    with tempfile.TemporaryDirectory(prefix="rcs-inventory-seed-", dir=target.parent) as tmp:
        staged = Path(tmp) / "inventory.sqlite"
        inventory = Inventory(staged)
        try:
            for lines, actions in fixtures:
                ident = inventory.submit(buyer, lines)["id"]
                for action in actions:
                    actor = finance if action in {"approve", "reject"} else buyer
                    inventory.advance(actor, ident, action)
            snapshot = inventory.snapshot(buyer)
        finally:
            inventory.db.close()
        # Same-filesystem exclusive publication, including under concurrent launch.
        # If hard links are unsupported, fail closed; never replace existing data.
        os.link(staged, target)
    return {"scope": "synthetic_inventory_demo", "requests": len(snapshot["requests"]),
            "states": sorted(row["state"] for row in snapshot["requests"])}
