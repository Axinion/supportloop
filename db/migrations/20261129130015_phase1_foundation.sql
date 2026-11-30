CREATE SCHEMA IF NOT EXISTS supportloop;
REVOKE ALL ON SCHEMA supportloop FROM PUBLIC, anon, authenticated;

CREATE TABLE supportloop.sessions (
    id uuid PRIMARY KEY,
    owner_hash text NOT NULL,
    creation_key uuid NOT NULL,
    scenario_id text NOT NULL CHECK (scenario_id IN ('D01','D02','D03','D04','D05','D06')),
    mode text NOT NULL DEFAULT 'chat' CHECK (mode IN ('chat','voice')),
    version integer NOT NULL DEFAULT 0 CHECK (version >= 0),
    generation integer NOT NULL DEFAULT 0 CHECK (generation >= 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    expires_at timestamptz NOT NULL DEFAULT now() + interval '24 hours',
    UNIQUE (owner_hash, creation_key)
);
CREATE INDEX sessions_expiry_idx ON supportloop.sessions(expires_at);
CREATE TABLE supportloop.customer_snapshots (
    session_id uuid PRIMARY KEY REFERENCES supportloop.sessions(id) ON DELETE CASCADE,
    scenario_id text NOT NULL,
    data jsonb NOT NULL,
    verified boolean NOT NULL DEFAULT false
);
CREATE TABLE supportloop.messages (
    id uuid PRIMARY KEY,
    session_id uuid NOT NULL REFERENCES supportloop.sessions(id) ON DELETE CASCADE,
    generation integer NOT NULL,
    ordinal integer NOT NULL,
    role text NOT NULL CHECK (role IN ('user','assistant','system')),
    text text NOT NULL CHECK (char_length(text) BETWEEN 1 AND 4000),
    mode text NOT NULL CHECK (mode IN ('chat','voice')),
    status text NOT NULL CHECK (status IN ('saved','completed','interrupted')),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (session_id, ordinal)
);
CREATE TABLE supportloop.operations (
    session_id uuid NOT NULL REFERENCES supportloop.sessions(id) ON DELETE CASCADE,
    request_id uuid NOT NULL,
    fingerprint text NOT NULL,
    kind text NOT NULL CHECK (kind IN ('message','reset','mode')),
    result jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (session_id, request_id)
);
CREATE TABLE supportloop.runs (
    id uuid PRIMARY KEY,
    session_id uuid NOT NULL REFERENCES supportloop.sessions(id) ON DELETE CASCADE,
    turn_id uuid NOT NULL REFERENCES supportloop.messages(id),
    version integer NOT NULL,
    status text NOT NULL CHECK (status IN ('pending','running','completed','failed','cancelled')),
    created_at timestamptz NOT NULL DEFAULT now(),
    completed_at timestamptz,
    UNIQUE (session_id, turn_id)
);
CREATE INDEX runs_session_idx ON supportloop.runs(session_id);
CREATE TABLE supportloop.run_events (
    run_id uuid NOT NULL REFERENCES supportloop.runs(id) ON DELETE CASCADE,
    sequence integer NOT NULL CHECK (sequence > 0),
    type text NOT NULL,
    payload jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (run_id, sequence)
);
ALTER TABLE supportloop.sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE supportloop.customer_snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE supportloop.messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE supportloop.operations ENABLE ROW LEVEL SECURITY;
ALTER TABLE supportloop.runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE supportloop.run_events ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON ALL TABLES IN SCHEMA supportloop FROM PUBLIC, anon, authenticated;
COMMENT ON SCHEMA supportloop IS 'Backend-owned fictional demo state. Access is scoped by hashed HttpOnly owner credential in the API.';
