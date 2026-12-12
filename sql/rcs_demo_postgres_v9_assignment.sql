-- UX-04 (RCS-30): named technician assignment, append-only.
-- Synthetic preview only. Apply on a test database first; applying it on the
-- hosted preview requires the team's explicit approval (no remote migration by default).
-- Until applied, the application reports assignment as unavailable (HTTP 503)
-- and every other dossier feature keeps working.
BEGIN;
CREATE TABLE IF NOT EXISTS rcs_demo.demo_assignment (
 trace_id TEXT PRIMARY KEY REFERENCES rcs_demo.demo_event(trace_id),
 resource_id TEXT NOT NULL REFERENCES rcs_demo.demo_resource(resource_id),
 assignee TEXT NOT NULL CHECK(length(assignee) BETWEEN 1 AND 80),
 timestamp_utc TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS demo_assignment_resource ON rcs_demo.demo_assignment(resource_id, timestamp_utc, trace_id);
-- Insert and read only: no UPDATE or DELETE grant, so the trail cannot be rewritten.
GRANT SELECT, INSERT ON rcs_demo.demo_assignment TO rcs_runtime;
COMMIT;
