-- Bounded synthetic identity state, no plaintext passwords or bearer tokens.
CREATE TABLE rcs_demo.demo_identity_state (
 singleton INTEGER PRIMARY KEY CHECK(singleton=1),
 revision BIGINT NOT NULL CHECK(revision>=0),
 payload TEXT NOT NULL CHECK(octet_length(payload)<=262144)
);
INSERT INTO rcs_demo.demo_identity_state VALUES (1,0,'{}');
GRANT SELECT ON rcs_demo.demo_identity_state TO rcs_runtime;
GRANT UPDATE (revision,payload) ON rcs_demo.demo_identity_state TO rcs_runtime;
