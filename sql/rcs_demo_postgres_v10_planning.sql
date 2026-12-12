-- Planification de maintenance (RCS-44, parcours technicien): append-only log of human planning decisions,
-- technician unavailability (ABS-*) and dismissed AI proposals (AIP-*); accepted proposals are 'create' events.
-- Synthetic preview only. Apply on a test database first; applying it on the
-- hosted preview requires the team's explicit approval (no remote migration by default).
-- Until applied, the planning API answers 503 planning_unavailable and every other
-- feature keeps working. The weekly synthetic plan itself is computed, never stored.
BEGIN;
CREATE TABLE IF NOT EXISTS rcs_demo.demo_planning_event (
 ordinal BIGSERIAL UNIQUE,
 event_id TEXT PRIMARY KEY CHECK(length(event_id) = 36),
 slot_id TEXT NOT NULL CHECK(slot_id ~ '^(PLAN-[0-9]{4}W[0-9]{2}-[0-9]{2}|SLOT-[0-9a-f]{12}|ABS-[0-9a-f]{12}|AIP-SIM-[0-9]{3}-[0-9]{4}W[0-9]{2})$'),
 action TEXT NOT NULL CHECK(action IN ('create','reschedule','assign','start','complete','cancel','absence','dismiss_proposal')),
 role TEXT NOT NULL CHECK(length(role) BETWEEN 1 AND 40),
 actor TEXT NOT NULL CHECK(length(actor) BETWEEN 1 AND 120),
 timestamp_utc TEXT NOT NULL,
 data TEXT NOT NULL CHECK(length(data) <= 2000)
);
CREATE INDEX IF NOT EXISTS demo_planning_event_slot ON rcs_demo.demo_planning_event(slot_id, ordinal);
-- Insert and read only: no UPDATE or DELETE grant, so the trail cannot be rewritten.
GRANT SELECT, INSERT ON rcs_demo.demo_planning_event TO rcs_runtime;
GRANT USAGE ON SEQUENCE rcs_demo.demo_planning_event_ordinal_seq TO rcs_runtime;
COMMIT;
