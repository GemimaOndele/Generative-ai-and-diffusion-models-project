-- Run as schema owner after creating the rcs_runtime login with no admin privileges.
GRANT USAGE ON SCHEMA rcs_demo TO rcs_runtime;
GRANT SELECT ON ALL TABLES IN SCHEMA rcs_demo TO rcs_runtime;
GRANT INSERT ON rcs_demo.demo_resource, rcs_demo.demo_event, rcs_demo.demo_ticket_photo, rcs_demo.demo_ticket_observation, rcs_demo.demo_quote_amount, rcs_demo.demo_dossier_message, rcs_demo.demo_assistant_feedback, rcs_demo.stock_request, rcs_demo.stock_line, rcs_demo.stock_event TO rcs_runtime;
GRANT UPDATE (kind,state) ON rcs_demo.demo_resource TO rcs_runtime;
GRANT UPDATE (state) ON rcs_demo.stock_request TO rcs_runtime;
GRANT UPDATE (quantity) ON rcs_demo.stock_item TO rcs_runtime;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA rcs_demo TO rcs_runtime;
