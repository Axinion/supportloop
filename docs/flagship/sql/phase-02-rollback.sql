-- Apply only in a reviewed isolated environment, after stopping the app.
-- This removes Phase 02 ticket data; existing action receipts/messages remain.
ALTER TABLE supportloop.messages DROP COLUMN ticket_id;
ALTER TABLE supportloop.messages DROP COLUMN author_kind;
DROP TABLE supportloop.ticket_notes;
DROP TABLE supportloop.ticket_audit;
DROP TABLE supportloop.agent_access;
DROP TABLE supportloop.tickets;
ALTER TABLE supportloop.sessions DROP COLUMN control_mode;
DELETE FROM supportloop.operations WHERE kind IN ('ticket','agent_access');
ALTER TABLE supportloop.operations DROP CONSTRAINT operations_kind_check;
ALTER TABLE supportloop.operations ADD CONSTRAINT operations_kind_check
    CHECK (kind IN ('message','reset','mode','run','retry','cancel','challenge','verify','confirm','reference'));
