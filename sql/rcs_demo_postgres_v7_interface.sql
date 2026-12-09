BEGIN;
ALTER TABLE rcs_demo.demo_profile_preference
 ADD COLUMN IF NOT EXISTS ui_locale TEXT NOT NULL DEFAULT 'fr-FR' CHECK(ui_locale IN ('fr-FR','en-US')),
 ADD COLUMN IF NOT EXISTS notice_level TEXT NOT NULL DEFAULT 'all' CHECK(notice_level IN ('all','priority','silent')),
 ADD COLUMN IF NOT EXISTS notice_filter TEXT NOT NULL DEFAULT 'all' CHECK(notice_filter IN ('all','priority'));
GRANT UPDATE (ui_locale,notice_level,notice_filter) ON rcs_demo.demo_profile_preference TO rcs_runtime;
COMMIT;
