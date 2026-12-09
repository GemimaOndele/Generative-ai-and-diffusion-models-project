-- Synthetic account votes, closed prompt set, no conversation storage.
CREATE TABLE rcs_demo.demo_pair_preference (
 reviewer TEXT NOT NULL, case_id TEXT NOT NULL,
 choice TEXT NOT NULL CHECK(choice IN ('A','B','tie')),
 created_utc TEXT NOT NULL,
 PRIMARY KEY(reviewer,case_id)
);
GRANT SELECT, INSERT ON rcs_demo.demo_pair_preference TO rcs_runtime;
