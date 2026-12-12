-- Isolated synthetic preview. No patient data. Run only on a fresh dedicated database.
CREATE SCHEMA rcs_demo;
CREATE TABLE rcs_demo.demo_meta (version TEXT PRIMARY KEY NOT NULL);
CREATE TABLE rcs_demo.demo_resource (
 resource_id TEXT PRIMARY KEY, organisation TEXT NOT NULL CHECK(organisation='DEMO'),
 service TEXT NOT NULL CHECK(service='RAD'), kind TEXT NOT NULL, state TEXT NOT NULL,
 supplier_identity TEXT
);
CREATE TABLE rcs_demo.demo_event (
 trace_id TEXT PRIMARY KEY, resource_id TEXT NOT NULL REFERENCES rcs_demo.demo_resource(resource_id),
 role TEXT NOT NULL, action TEXT NOT NULL, before TEXT NOT NULL, after TEXT NOT NULL, timestamp_utc TEXT NOT NULL
);
CREATE TABLE rcs_demo.demo_ticket_photo (
 resource_id TEXT PRIMARY KEY REFERENCES rcs_demo.demo_resource(resource_id), author TEXT NOT NULL, png BYTEA NOT NULL
);
CREATE TABLE rcs_demo.demo_ticket_observation (
 resource_id TEXT PRIMARY KEY REFERENCES rcs_demo.demo_resource(resource_id), author TEXT NOT NULL, payload TEXT NOT NULL
);
CREATE TABLE rcs_demo.demo_quote_amount (
 resource_id TEXT PRIMARY KEY REFERENCES rcs_demo.demo_resource(resource_id),
 euros_cents INTEGER NOT NULL CHECK(euros_cents BETWEEN 1 AND 100000000)
);
CREATE TABLE rcs_demo.demo_dossier_message (
 id TEXT PRIMARY KEY, resource_id TEXT NOT NULL REFERENCES rcs_demo.demo_resource(resource_id),
 channel TEXT NOT NULL, role TEXT NOT NULL, text TEXT NOT NULL, timestamp_utc TEXT NOT NULL,
 ordinal BIGINT GENERATED ALWAYS AS IDENTITY UNIQUE
);
CREATE TABLE rcs_demo.demo_assistant_feedback (
 receipt TEXT PRIMARY KEY, role TEXT NOT NULL, model TEXT NOT NULL,
 rating TEXT NOT NULL CHECK(rating IN ('helpful','unhelpful')), timestamp_utc TEXT NOT NULL
);
CREATE TABLE rcs_demo.stock_item (
 sku TEXT PRIMARY KEY, label TEXT NOT NULL, family TEXT NOT NULL,
 quantity INTEGER CHECK(quantity IS NULL OR quantity>=0), minimum INTEGER, target INTEGER,
 daily_use DOUBLE PRECISION, unit_cents INTEGER NOT NULL CHECK(unit_cents>=0)
);
CREATE TABLE rcs_demo.stock_request (
 id TEXT PRIMARY KEY, state TEXT NOT NULL CHECK(state IN ('submitted','approved','rejected','ordered','received')),
 total_cents BIGINT NOT NULL CHECK(total_cents>=0), created_utc TEXT NOT NULL
);
CREATE TABLE rcs_demo.stock_line (
 request_id TEXT REFERENCES rcs_demo.stock_request(id), sku TEXT REFERENCES rcs_demo.stock_item(sku),
 quantity INTEGER NOT NULL CHECK(quantity BETWEEN 1 AND 100), unit_cents INTEGER NOT NULL CHECK(unit_cents>=0),
 PRIMARY KEY(request_id, sku)
);
CREATE TABLE rcs_demo.stock_event (
 id TEXT PRIMARY KEY, request_id TEXT NOT NULL REFERENCES rcs_demo.stock_request(id),
 action TEXT NOT NULL, role TEXT NOT NULL, utc TEXT NOT NULL,
 ordinal BIGINT GENERATED ALWAYS AS IDENTITY UNIQUE
);
CREATE INDEX demo_message_scope ON rcs_demo.demo_dossier_message(resource_id,channel,ordinal);
INSERT INTO rcs_demo.demo_meta VALUES ('rcs-synthetic-workflow-v1');
INSERT INTO rcs_demo.demo_resource VALUES
 ('DEMO-INCIDENT','DEMO','RAD','incident','new',NULL),
 ('DEMO-REPLACEMENT','DEMO','RAD','replacement','technical_review','DEMO-SUPPLIER');
INSERT INTO rcs_demo.stock_item VALUES
 ('P-001','Filtre de respirateur (exemple)','Respirateur',8,10,20,1.0,3500),
 ('P-002','Accessoire de pompe (exemple)','Pompe à perfusion',4,6,15,0.5,5500),
 ('P-003','Kit d''entretien (exemple)','Incubateur',12,4,12,0.2,12000),
 ('P-004','Accessoire de moniteur (exemple)','Moniteur',5,5,15,0.4,8000),
 ('E-001','Équipement de remplacement (exemple)','Parc biomédical',1,2,3,0.05,250000),
 ('S-001','Prestation de maintenance (exemple)','Service',NULL,NULL,NULL,NULL,30000);
