-- UX-01 (RCS-38): index for the bounded dossier history read
-- (latest HISTORY_LIMIT events of each visible dossier, newest first).
-- Pure index, no data change, no new grant. Apply on a test database first; applying
-- it on the hosted preview requires the team's explicit approval. Without it the
-- application stays correct, only the history read is slower on a large log.
CREATE INDEX IF NOT EXISTS demo_event_recent ON rcs_demo.demo_event(resource_id, timestamp_utc, trace_id);
