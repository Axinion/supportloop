ALTER TABLE supportloop.operations DROP CONSTRAINT operations_kind_check;
ALTER TABLE supportloop.operations ADD CONSTRAINT operations_kind_check CHECK(kind IN ('message','reset','mode','run','retry','cancel','challenge','verify','confirm','reference'));
ALTER TABLE supportloop.runs DROP CONSTRAINT runs_response_kind_check;
ALTER TABLE supportloop.runs ADD CONSTRAINT runs_response_kind_check CHECK(response_kind IN ('model','policy_hold','grounded','tools'));
ALTER TABLE supportloop.runs ADD COLUMN tool_failure text CHECK(tool_failure IN ('persistent_timeout','rate_limit'));
CREATE TABLE supportloop.identity_challenges (
 id uuid PRIMARY KEY, session_id uuid NOT NULL REFERENCES supportloop.sessions(id) ON DELETE CASCADE,
 generation integer NOT NULL, scenario_id text NOT NULL, code_hash text NOT NULL,
 consumed boolean NOT NULL DEFAULT false, expires_at timestamptz NOT NULL DEFAULT now()+interval '5 minutes'
);
CREATE INDEX challenge_session_idx ON supportloop.identity_challenges(session_id,generation);
CREATE TABLE supportloop.action_proposals (
 id uuid PRIMARY KEY,session_id uuid NOT NULL REFERENCES supportloop.sessions(id) ON DELETE CASCADE,
 generation integer NOT NULL,run_id uuid NOT NULL REFERENCES supportloop.runs(id) ON DELETE CASCADE,
 payload jsonb NOT NULL, facts_hash text NOT NULL, policy_checksums jsonb NOT NULL,
 status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','cancelled','committed')),
 expires_at timestamptz NOT NULL DEFAULT now()+interval '5 minutes'
);
CREATE INDEX proposal_session_idx ON supportloop.action_proposals(session_id,generation,status);
CREATE TABLE supportloop.action_ledger (
 id uuid PRIMARY KEY,session_id uuid NOT NULL REFERENCES supportloop.sessions(id) ON DELETE CASCADE,
 generation integer NOT NULL,kind text NOT NULL CHECK(kind IN ('refund','review')),
 invoice text NOT NULL,payload jsonb NOT NULL,run_id uuid REFERENCES supportloop.runs(id) ON DELETE SET NULL,
 created_at timestamptz NOT NULL DEFAULT now(),UNIQUE(session_id,generation,kind,invoice)
);
ALTER TABLE supportloop.identity_challenges ENABLE ROW LEVEL SECURITY;
ALTER TABLE supportloop.action_proposals ENABLE ROW LEVEL SECURITY;
ALTER TABLE supportloop.action_ledger ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON supportloop.identity_challenges,supportloop.action_proposals,supportloop.action_ledger FROM PUBLIC,anon,authenticated;
