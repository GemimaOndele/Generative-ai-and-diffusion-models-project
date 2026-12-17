-- Additive profile-image migration; synthetic preview only.
BEGIN;
ALTER TABLE rcs_demo.demo_profile_preference ADD COLUMN IF NOT EXISTS photo_png BYTEA CHECK(photo_png IS NULL OR octet_length(photo_png)<=150000);
GRANT UPDATE (photo_png) ON rcs_demo.demo_profile_preference TO rcs_runtime;
COMMIT;
