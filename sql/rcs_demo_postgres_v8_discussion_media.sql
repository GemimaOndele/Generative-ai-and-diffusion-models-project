BEGIN;
CREATE TABLE IF NOT EXISTS rcs_demo.demo_dossier_media (
 message_id TEXT PRIMARY KEY REFERENCES rcs_demo.demo_dossier_message(id),
 mime TEXT NOT NULL CHECK(mime IN ('image/png','audio/wav','audio/webm','audio/ogg','audio/mp4','video/webm','video/mp4')),
 payload BYTEA NOT NULL, bytes INTEGER NOT NULL CHECK(bytes BETWEEN 16 AND 2000000),
 sha256 TEXT NOT NULL CHECK(sha256 ~ '^[0-9a-f]{64}$'),
 CHECK(octet_length(payload)=bytes)
);
GRANT SELECT, INSERT ON rcs_demo.demo_dossier_media TO rcs_runtime;
COMMIT;
