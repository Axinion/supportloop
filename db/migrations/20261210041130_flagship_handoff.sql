-- Private, per-session fictional support sandbox. Existing migration bytes stay immutable.
ALTER TABLE supportloop.sessions ADD COLUMN control_mode text NOT NULL DEFAULT 'ai'
    CHECK (control_mode IN ('ai','human'));
CREATE TABLE supportloop.tickets (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id uuid NOT NULL REFERENCES supportloop.sessions(id) ON DELETE CASCADE,
    generation integer NOT NULL CHECK (generation >= 0),
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    status text NOT NULL DEFAULT 'queued' CHECK (status IN ('open','queued','assigned','in_progress','resolved','reopened')),
    priority text NOT NULL DEFAULT 'normal' CHECK (priority IN ('low','normal','high')),
    reason text NOT NULL CHECK (reason IN ('customer_request','missing_evidence','policy_conflict','repeated_failure','contract_review')),
    assignee text CHECK (assignee = 'demo_agent'),
    handoff jsonb NOT NULL,
    resolution text CHECK (char_length(resolution) <= 500),
    feedback text CHECK (feedback IN ('helpful','unhelpful')),
    review_receipt_id uuid REFERENCES supportloop.action_ledger(id) ON DELETE SET NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    resolved_at timestamptz,
    UNIQUE(session_id,generation)
);
CREATE INDEX tickets_session_status_idx ON supportloop.tickets(session_id,generation,status,updated_at DESC);
CREATE TABLE supportloop.ticket_audit (
    sequence bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id uuid NOT NULL REFERENCES supportloop.tickets(id) ON DELETE CASCADE,
    version integer NOT NULL,
    kind text NOT NULL,
    actor text NOT NULL CHECK (actor IN ('customer','demo_agent','system')),
    detail text NOT NULL CHECK (char_length(detail) <= 500),
    visibility text NOT NULL DEFAULT 'public' CHECK (visibility IN ('public','internal')),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ticket_audit_ticket_idx ON supportloop.ticket_audit(ticket_id,sequence);
CREATE TABLE supportloop.ticket_notes (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    ticket_id uuid NOT NULL REFERENCES supportloop.tickets(id) ON DELETE CASCADE,
    text text NOT NULL CHECK (char_length(text) BETWEEN 1 AND 2000),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ticket_notes_ticket_idx ON supportloop.ticket_notes(ticket_id,created_at,id);
CREATE TABLE supportloop.agent_access (
    session_id uuid PRIMARY KEY REFERENCES supportloop.sessions(id) ON DELETE CASCADE,
    owner_hash text NOT NULL,
    generation integer NOT NULL,
    token_hash text NOT NULL UNIQUE,
    expires_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE supportloop.messages ADD COLUMN author_kind text CHECK (author_kind IN ('customer','ai','human'));
ALTER TABLE supportloop.messages ADD COLUMN ticket_id uuid REFERENCES supportloop.tickets(id) ON DELETE SET NULL;
CREATE INDEX messages_ticket_idx ON supportloop.messages(ticket_id,ordinal) WHERE ticket_id IS NOT NULL;
ALTER TABLE supportloop.operations DROP CONSTRAINT operations_kind_check;
ALTER TABLE supportloop.operations ADD CONSTRAINT operations_kind_check
    CHECK (kind IN ('message','reset','mode','run','retry','cancel','challenge','verify','confirm','reference','ticket','agent_access'));
ALTER TABLE supportloop.tickets ENABLE ROW LEVEL SECURITY;
ALTER TABLE supportloop.ticket_audit ENABLE ROW LEVEL SECURITY;
ALTER TABLE supportloop.ticket_notes ENABLE ROW LEVEL SECURITY;
ALTER TABLE supportloop.agent_access ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON supportloop.tickets,supportloop.ticket_audit,supportloop.ticket_notes,supportloop.agent_access FROM PUBLIC,anon,authenticated;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA supportloop FROM PUBLIC,anon,authenticated;
COMMENT ON TABLE supportloop.tickets IS 'One minimal support case per owned session generation; fictional agent sandbox, never a global operational inbox.';
COMMENT ON TABLE supportloop.ticket_notes IS 'Agent-only notes: excluded from public transcripts, model context, speech and customer audit views.';
