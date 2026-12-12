"""Persistent local synthetic workflow, isolated from the canonical AI4I DB.

Only the two fixed demonstration resources are created; no hospital data.
SQLite writes are transactional and access policy is rechecked on every action.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import json
from uuid import uuid4

from .access_policy import Principal, Resource, allowed
from .discussion_media import metadata, encoded, TOTAL_LIMIT
from .maintenance_planning import PlanningUnavailable, EVENT_LIMIT as PLANNING_EVENT_LIMIT, dump as planning_dump, load as planning_load
from .demo_workflow import (EDGES, Event, new_ticket, may_view_ticket_photo, validate_quote_amount,
                            may_view_quote, discussion_channel, dossier_message, check_expected_state,
                            history_row, HISTORY_LIMIT, check_assign, assignee_blocks,
                            AssignmentUnavailable)


SCHEMA_VERSION = "rcs-synthetic-workflow-v1"
SCHEMA = """
CREATE TABLE demo_meta (version TEXT PRIMARY KEY NOT NULL);
CREATE TABLE demo_resource (
    resource_id TEXT PRIMARY KEY NOT NULL,
    organisation TEXT NOT NULL CHECK(organisation='DEMO'),
    service TEXT NOT NULL CHECK(service='RAD'),
    kind TEXT NOT NULL,
    state TEXT NOT NULL,
    supplier_identity TEXT
);
CREATE TABLE demo_event (
    trace_id TEXT PRIMARY KEY NOT NULL,
    resource_id TEXT NOT NULL REFERENCES demo_resource(resource_id),
    role TEXT NOT NULL, action TEXT NOT NULL, before TEXT NOT NULL,
    after TEXT NOT NULL, timestamp_utc TEXT NOT NULL
);
CREATE TRIGGER demo_event_no_update BEFORE UPDATE ON demo_event
BEGIN SELECT RAISE(ABORT,'demo audit is append-only'); END;
CREATE TRIGGER demo_event_no_delete BEFORE DELETE ON demo_event
BEGIN SELECT RAISE(ABORT,'demo audit is append-only'); END;
"""
FIXTURES = (
    ("DEMO-INCIDENT", "DEMO", "RAD", "incident", "new", None),
    ("DEMO-REPLACEMENT", "DEMO", "RAD", "replacement", "technical_review", "DEMO-SUPPLIER"),
)


def visible_to(principal, resource):
    """Same rule as the dossier list: an allowed action from the current state, or the view right."""
    return allowed(principal, "view", resource) or any(
        kind == resource.kind and state == resource.state and allowed(principal, action, resource)
        for kind, action, state in EDGES)


class SQLiteDemoWorkflow:
    def __init__(self, directory):
        root = Path(directory).expanduser()
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if root.is_symlink() or not root.is_dir():
            raise ValueError("dedicated local demo directory required")
        self.path = root / "rcs_synthetic_workflow_v1.sqlite"
        if self.path.is_symlink():
            raise ValueError("symlink database refused")
        # Never initialize over another existing database.
        new = not self.path.exists()
        with self._connection(create=new) as db:
            if new:
                db.executescript("BEGIN IMMEDIATE;\n" + SCHEMA)
                db.execute("INSERT INTO demo_meta VALUES (?)", (SCHEMA_VERSION,))
                db.executemany("INSERT INTO demo_resource VALUES (?,?,?,?,?,?)", FIXTURES)
                db.commit()
            else:
                try:
                    versions = db.execute("SELECT version FROM demo_meta").fetchall()
                    if [r[0] for r in versions] != [SCHEMA_VERSION]:
                        raise ValueError("unexpected demo schema")
                    ids = {r[0] for r in db.execute("SELECT resource_id FROM demo_resource")}
                    if ids - {r[0] for r in FIXTURES} != {item for item in ids if item.startswith('TICKET-')} or not {r[0] for r in FIXTURES} <= ids:
                        raise ValueError("unexpected demo resources")
                except sqlite3.Error as exc:
                    raise ValueError("not a compatible synthetic workflow database") from exc
            db.execute("CREATE INDEX IF NOT EXISTS demo_event_recent ON demo_event(resource_id, timestamp_utc, trace_id)")
            db.execute("""CREATE TABLE IF NOT EXISTS demo_ticket_photo (
                resource_id TEXT PRIMARY KEY REFERENCES demo_resource(resource_id),
                author TEXT NOT NULL, png BLOB NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS demo_ticket_observation (
                resource_id TEXT PRIMARY KEY REFERENCES demo_resource(resource_id),
                author TEXT NOT NULL, payload TEXT NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS demo_quote_amount (
                resource_id TEXT PRIMARY KEY REFERENCES demo_resource(resource_id),
                euros_cents INTEGER NOT NULL CHECK(euros_cents BETWEEN 1 AND 100000000)
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS demo_dossier_message (
                id TEXT PRIMARY KEY NOT NULL,
                resource_id TEXT NOT NULL REFERENCES demo_resource(resource_id),
                channel TEXT NOT NULL, role TEXT NOT NULL, text TEXT NOT NULL, timestamp_utc TEXT NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS demo_dossier_media (
                message_id TEXT PRIMARY KEY REFERENCES demo_dossier_message(id),
                mime TEXT NOT NULL, payload BLOB NOT NULL, bytes INTEGER NOT NULL,
                sha256 TEXT NOT NULL
            )""")
            # UX-04: append-only named assignments, one row per (re)assignment event.
            db.execute("""CREATE TABLE IF NOT EXISTS demo_assignment (
                trace_id TEXT PRIMARY KEY NOT NULL REFERENCES demo_event(trace_id),
                resource_id TEXT NOT NULL REFERENCES demo_resource(resource_id),
                assignee TEXT NOT NULL, timestamp_utc TEXT NOT NULL
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS demo_assignment_latest "
                       "ON demo_assignment(resource_id, timestamp_utc, trace_id)")
            db.execute("""CREATE TRIGGER IF NOT EXISTS demo_assignment_no_update BEFORE UPDATE ON demo_assignment
                BEGIN SELECT RAISE(ABORT,'assignment audit is append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS demo_assignment_no_delete BEFORE DELETE ON demo_assignment
                BEGIN SELECT RAISE(ABORT,'assignment audit is append-only'); END""")
            # Planning: append-only human decisions (maintenance_planning folds them).
            db.execute("""CREATE TABLE IF NOT EXISTS demo_planning_event (
                event_id TEXT PRIMARY KEY, slot_id TEXT NOT NULL, action TEXT NOT NULL, role TEXT NOT NULL,
                actor TEXT NOT NULL, timestamp_utc TEXT NOT NULL, data TEXT NOT NULL CHECK(length(data) <= 2000))""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS demo_planning_no_update BEFORE UPDATE ON demo_planning_event
                BEGIN SELECT RAISE(ABORT,'planning audit is append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS demo_planning_no_delete BEFORE DELETE ON demo_planning_event
                BEGIN SELECT RAISE(ABORT,'planning audit is append-only'); END""")
            db.execute("""CREATE TABLE IF NOT EXISTS demo_assistant_feedback (
                receipt TEXT PRIMARY KEY NOT NULL, role TEXT NOT NULL, model TEXT NOT NULL,
                rating TEXT NOT NULL CHECK(rating IN ('helpful','unhelpful')),
                timestamp_utc TEXT NOT NULL
            )""")
            db.commit()
        self.path.chmod(0o600)

    @contextmanager
    def _connection(self, create=False):
        # Read/write mode refuses to silently create an empty DB after a fault.
        mode = 'rwc' if create else 'rw'
        db = sqlite3.connect(self.path.resolve().as_uri() + '?mode=' + mode, uri=True, timeout=5)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            yield db
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def _assignments_available(self, db):
        return True

    def _planning_available(self, db):
        return True

    def _planning_rows(self, db):
        return [planning_load(r) for r in db.execute(
            "SELECT event_id, slot_id, action, role, actor, timestamp_utc, data FROM demo_planning_event "
            "ORDER BY rowid LIMIT ?", (PLANNING_EVENT_LIMIT,))]

    def planning_events(self):
        with self._connection() as db:
            if not self._planning_available(db):
                raise PlanningUnavailable("planning table missing")
            return self._planning_rows(db)

    def planning_decide(self, decide):
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if not self._planning_available(db):
                raise PlanningUnavailable("planning table missing")
            events = self._planning_rows(db)
            if len(events) >= PLANNING_EVENT_LIMIT:
                raise OverflowError("planning limit")
            event = decide(events)
            db.execute("INSERT INTO demo_planning_event (event_id, slot_id, action, role, actor, timestamp_utc, data) "
                       "VALUES (?,?,?,?,?,?,?)", (event["event_id"], event["slot_id"], event["action"], event["role"],
                                                  event["actor"], event["timestamp_utc"], planning_dump(event)))
            db.commit()
            return event

    def _current_assignee(self, db, resource_id):
        if not self._assignments_available(db):
            return None
        row = db.execute("SELECT assignee FROM demo_assignment WHERE resource_id=? "
                         "ORDER BY timestamp_utc DESC, trace_id DESC LIMIT 1", (resource_id,)).fetchone()
        return row[0] if row else None

    def assign(self, principal, resource_id, assignee_identity, expected_state=None):
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if not self._assignments_available(db):
                raise AssignmentUnavailable("assignment table missing")
            row = db.execute("SELECT * FROM demo_resource WHERE resource_id=?", (resource_id,)).fetchone()
            resource = self._resource(row) if row is not None else None
            action = check_assign(principal, resource, assignee_identity,
                                  self._current_assignee(db, resource_id), expected_state)
            event = Event(str(uuid4()), resource_id, principal.role.value, action,
                          resource.state, resource.state, datetime.now(timezone.utc).isoformat())
            db.execute("INSERT INTO demo_event VALUES (?,?,?,?,?,?,?)",
                       (event.trace_id, event.resource_id, event.role, event.action,
                        event.before, event.after, event.timestamp_utc))
            db.execute("INSERT INTO demo_assignment VALUES (?,?,?,?)",
                       (event.trace_id, resource_id, assignee_identity, event.timestamp_utc))
            db.commit()
            return event

    @staticmethod
    def _resource(row):
        return Resource(row["organisation"], row["service"], row["resource_id"],
                        row["kind"], row["state"], row["supplier_identity"])

    def create_ticket(self, principal, photo=None, observation=None):
        resource, event = new_ticket(principal)
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT COUNT(*) FROM demo_resource").fetchone()[0] >= 102:
                raise OverflowError("ticket limit")
            db.execute("INSERT INTO demo_resource VALUES (?,?,?,?,?,?)",
                       (resource.resource_id, resource.organisation, resource.service,
                        resource.kind, resource.state, resource.supplier_identity))
            db.execute("INSERT INTO demo_event VALUES (?,?,?,?,?,?,?)",
                       (event.trace_id, event.resource_id, event.role, event.action,
                        event.before, event.after, event.timestamp_utc))
            if photo is not None:
                db.execute("INSERT INTO demo_ticket_photo VALUES (?,?,?)",
                           (resource.resource_id, principal.identity, photo))
            if observation:
                db.execute("INSERT INTO demo_ticket_observation VALUES (?,?,?)",
                           (resource.resource_id, principal.identity, json.dumps(observation, ensure_ascii=False)))
            db.commit()
        return event

    def ticket_observation(self, principal, resource_id):
        with self._connection() as db:
            row = db.execute("""SELECT demo_resource.*, author, payload FROM demo_ticket_observation
                                JOIN demo_resource USING (resource_id)
                                WHERE resource_id=?""", (resource_id,)).fetchone()
            if row is None or not may_view_ticket_photo(principal, self._resource(row), row["author"]):
                raise PermissionError("operation denied")
            return json.loads(row["payload"])

    def ticket_photo(self, principal, resource_id):
        with self._connection() as db:
            row = db.execute("""SELECT demo_resource.*, author, png FROM demo_ticket_photo
                                JOIN demo_resource USING (resource_id)
                                WHERE resource_id=?""", (resource_id,)).fetchone()
            if row is None or not may_view_ticket_photo(principal, self._resource(row), row["author"]):
                raise PermissionError("operation denied")
            return row["png"]

    def discussion(self, principal, resource_id, text=None, attachment=None):
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE" if text is not None else "BEGIN")
            row = db.execute("SELECT * FROM demo_resource WHERE resource_id=?", (resource_id,)).fetchone()
            channel = discussion_channel(principal, self._resource(row) if row is not None else None)
            if channel is None:
                raise PermissionError("operation denied")
            rows = [dict(message) for message in db.execute(
                "SELECT id,role,text,timestamp_utc FROM demo_dossier_message "
                "WHERE resource_id=? AND channel=? ORDER BY rowid", (resource_id, channel))]
            for message in rows:
                media=db.execute("SELECT mime,bytes,sha256 FROM demo_dossier_media WHERE message_id=?",(message["id"],)).fetchone()
                if media:
                    from .discussion_media import TYPES
                    message["media"]={"mime":media[0],"kind":TYPES[media[0]],"bytes":media[1],"sha256":media[2]}
            if text is not None:
                if len(rows) >= 100:
                    raise OverflowError("message limit")
                message = dossier_message(principal, text)
                db.execute("INSERT INTO demo_dossier_message (id,resource_id,channel,role,text,timestamp_utc) VALUES (?,?,?,?,?,?)",
                           (message["id"], resource_id, channel, message["role"], message["text"], message["timestamp_utc"]))
                if attachment is not None:
                    mime,raw=attachment
                    if db.execute("SELECT COALESCE(SUM(bytes),0) FROM demo_dossier_media").fetchone()[0]+len(raw)>TOTAL_LIMIT:
                        raise OverflowError("media quota")
                    meta=metadata(mime,raw)
                    db.execute("INSERT INTO demo_dossier_media(message_id,mime,payload,bytes,sha256) VALUES (?,?,?,?,?)",
                               (message["id"],mime,raw,meta["bytes"],meta["sha256"]))
                    message["media"]=meta
                rows.append(message)
            db.commit()
            return {"channel": channel, "messages": rows}

    def discussion_media(self,principal,resource_id,message_id):
        with self._connection() as db:
            row=db.execute("SELECT * FROM demo_resource WHERE resource_id=?",(resource_id,)).fetchone()
            channel=discussion_channel(principal,self._resource(row) if row is not None else None)
            if channel is None:
                raise PermissionError("operation denied")
            media=db.execute("SELECT m.mime,m.payload,m.sha256 FROM demo_dossier_media m JOIN demo_dossier_message d ON d.id=m.message_id WHERE d.resource_id=? AND d.channel=? AND d.id=?",(resource_id,channel,message_id)).fetchone()
            if media is None:
                raise PermissionError("operation denied")
            result=encoded(media[0],bytes(media[1]))
            if result["sha256"]!=media[2]:
                raise ValueError("media integrity")
            return result

    def advance(self, principal: Principal, resource_id: str, action: str, quote_cents=None,
                expected_state=None):
        validate_quote_amount(action, quote_cents)
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM demo_resource WHERE resource_id=?", (resource_id,)).fetchone()
            if row is None:
                raise PermissionError("operation denied")
            resource = self._resource(row)
            check_expected_state(principal, action, resource, expected_state)
            if not allowed(principal, action, resource) or assignee_blocks(
                    principal, action, self._current_assignee(db, resource_id)):
                raise PermissionError("operation denied")
            edge = EDGES.get((resource.kind, action, resource.state))
            if edge is None:
                raise PermissionError("operation denied")
            kind, state = edge
            event = Event(str(uuid4()), resource_id, principal.role.value, action,
                          resource.state, state, datetime.now(timezone.utc).isoformat())
            db.execute("UPDATE demo_resource SET kind=?,state=? WHERE resource_id=?",
                       (kind, state, resource_id))
            if quote_cents is not None:
                db.execute("INSERT INTO demo_quote_amount VALUES (?,?)", (resource_id, quote_cents))
            db.execute("INSERT INTO demo_event VALUES (?,?,?,?,?,?,?)",
                       (event.trace_id, event.resource_id, event.role, event.action,
                        event.before, event.after, event.timestamp_utc))
            db.commit()
            return event

    def task_view(self, principal: Principal):
        with self._connection() as db:
            resources = [self._resource(row) for row in
                         db.execute("SELECT * FROM demo_resource ORDER BY resource_id")]
            authors = dict(db.execute("SELECT resource_id, author FROM demo_ticket_photo"))
            observations = dict(db.execute("SELECT resource_id, author FROM demo_ticket_observation"))
            quotes = dict(db.execute("SELECT resource_id, euros_cents FROM demo_quote_amount"))
            history, current = {}, {}
            ready = self._assignments_available(db)
            # Only dossiers the principal may see are read, and for each only its latest
            # HISTORY_LIMIT events through the (resource_id, timestamp_utc, trace_id) index:
            # the read under the transaction lock is bounded by visible dossiers x limit,
            # whatever the size of the append-only logs. Stable order: time, then trace id.
            for resource in resources:
                if not visible_to(principal, resource):
                    continue
                rows = db.execute("SELECT trace_id, resource_id, role, action, before, after, timestamp_utc "
                                  "FROM demo_event WHERE resource_id=? ORDER BY timestamp_utc DESC, trace_id DESC "
                                  "LIMIT ?", (resource.resource_id, HISTORY_LIMIT)).fetchall()
                assigned = {}
                if ready:
                    # Current assignee: one indexed lookup. Historical assignees: only the
                    # assignment rows inside the displayed window (indexed range).
                    current[resource.resource_id] = self._current_assignee(db, resource.resource_id)
                    if rows:
                        assigned = dict(db.execute(
                            "SELECT trace_id, assignee FROM demo_assignment WHERE resource_id=? AND timestamp_utc >= ?",
                            (resource.resource_id, rows[-1][6])))
                history[resource.resource_id] = [history_row(Event(*row), assigned.get(row[0])) for row in reversed(rows)]
        result = []
        for resource in resources:
            assignee = current.get(resource.resource_id)
            actions = sorted(action for kind, action, state in EDGES
                             if kind == resource.kind and state == resource.state
                             and allowed(principal, action, resource)
                             and not assignee_blocks(principal, action, assignee))
            if ready and allowed(principal, "assign", resource):
                actions = sorted(actions + ["assign"])
            if actions or allowed(principal, "view", resource):
                result.append({"resource_id": resource.resource_id, "kind": resource.kind,
                               "state": resource.state, "actions": actions,
                               "history": history.get(resource.resource_id, [])[-HISTORY_LIMIT:],
                               "assignee_identity": assignee,
                               **({"has_photo": True} if resource.resource_id in authors and
                                  may_view_ticket_photo(principal, resource, authors[resource.resource_id]) else {}),
                               **({"has_observation": True} if resource.resource_id in observations and
                                  may_view_ticket_photo(principal, resource, observations[resource.resource_id]) else {}),
                               **({"quote_cents": quotes[resource.resource_id]} if resource.resource_id in quotes and
                                  may_view_quote(principal, resource) else {})})
        return result

    def record_assistant_feedback(self, receipt, role, model, rating, timestamp):
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT COUNT(*) FROM demo_assistant_feedback").fetchone()[0] >= 5000:
                raise OverflowError("feedback limit")
            db.execute("INSERT INTO demo_assistant_feedback VALUES (?,?,?,?,?)",
                       (receipt, role, model, rating, timestamp))
            db.commit()

    def assistant_feedback_summary(self):
        """Aggregate stored ratings without exposing feedback receipts."""
        with self._connection() as db:
            rows = db.execute("SELECT model, rating, COUNT(*) FROM demo_assistant_feedback GROUP BY model, rating").fetchall()
        models = {}
        for model, rating, count in rows:
            if rating in ("helpful", "unhelpful"):
                models.setdefault(model, {"helpful": 0, "unhelpful": 0})[rating] = count
        return models

    def event_count(self):
        with self._connection() as db:
            return db.execute("SELECT COUNT(*) FROM demo_event").fetchone()[0]
