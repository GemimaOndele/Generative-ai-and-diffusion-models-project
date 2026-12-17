-- Apply as schema owner. Synthetic accounts only.
CREATE TABLE rcs_demo.demo_profile_preference (
 identity TEXT PRIMARY KEY,
 avatar TEXT NOT NULL CHECK(avatar IN ('','✚','⚙','◆')),
 language TEXT NOT NULL CHECK(language IN ('fr-FR','en-US')),
 speed INTEGER NOT NULL CHECK(speed BETWEEN 85 AND 135 AND speed % 5 = 0),
 theme TEXT NOT NULL CHECK(theme IN ('light','dark'))
);
GRANT SELECT, INSERT ON rcs_demo.demo_profile_preference TO rcs_runtime;
GRANT UPDATE (avatar,language,speed,theme) ON rcs_demo.demo_profile_preference TO rcs_runtime;
