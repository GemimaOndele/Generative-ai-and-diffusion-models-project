-- Additive, backwards-compatible settings migration. Apply as schema owner.
BEGIN;
ALTER TABLE rcs_demo.demo_profile_preference
 ADD COLUMN IF NOT EXISTS alert_volume INTEGER NOT NULL DEFAULT 80 CHECK(alert_volume BETWEEN 0 AND 100),
 ADD COLUMN IF NOT EXISTS turn_pause TEXT NOT NULL DEFAULT '2000' CHECK(turn_pause IN ('manual','1200','2000','3500'));
GRANT UPDATE (alert_volume,turn_pause) ON rcs_demo.demo_profile_preference TO rcs_runtime;
COMMIT;
