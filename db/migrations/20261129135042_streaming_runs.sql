ALTER TABLE supportloop.operations DROP CONSTRAINT operations_kind_check;
ALTER TABLE supportloop.operations ADD CONSTRAINT operations_kind_check
    CHECK (kind IN ('message','reset','mode','run','retry','cancel'));
ALTER TABLE supportloop.runs DROP CONSTRAINT runs_session_id_turn_id_key;
ALTER TABLE supportloop.runs
    ADD COLUMN generation integer NOT NULL DEFAULT 0,
    ADD COLUMN mode text NOT NULL DEFAULT 'chat' CHECK (mode IN ('chat','voice')),
    ADD COLUMN output_text text NOT NULL DEFAULT '',
    ADD COLUMN last_sequence integer NOT NULL DEFAULT 0,
    ADD COLUMN assistant_id uuid NOT NULL DEFAULT gen_random_uuid(),
    ADD COLUMN retry_of uuid REFERENCES supportloop.runs(id) ON DELETE SET NULL,
    ADD COLUMN worker_id uuid,
    ADD COLUMN lease_at timestamptz NOT NULL DEFAULT now(),
    ADD COLUMN model text,
    ADD COLUMN prompt jsonb NOT NULL DEFAULT '[]',
    ADD COLUMN prompt_version text NOT NULL DEFAULT 'phase-2.1',
    ADD COLUMN error_code text,
    ADD COLUMN error_detail text,
    ADD COLUMN failure_mode text CHECK (failure_mode IN ('timeout','rate_limit')),
    ADD COLUMN provider_ttft_ms integer,
    ADD COLUMN release_ms integer,
    ADD COLUMN total_ms integer,
    ADD COLUMN input_tokens integer,
    ADD COLUMN output_tokens integer,
    ADD COLUMN total_tokens integer,
    ADD COLUMN paid_estimate_usd double precision,
    ADD COLUMN usage_source text,
    ADD COLUMN finish_reason text,
    ADD COLUMN response_kind text NOT NULL DEFAULT 'model' CHECK (response_kind IN ('model','policy_hold'));
CREATE UNIQUE INDEX one_active_run_per_session ON supportloop.runs(session_id)
    WHERE status IN ('pending','running');
CREATE INDEX runs_recent_idx ON supportloop.runs(session_id, created_at DESC);
ALTER TABLE supportloop.messages ADD COLUMN run_id uuid REFERENCES supportloop.runs(id) ON DELETE SET NULL;
CREATE TABLE supportloop.provider_budget (
    day date PRIMARY KEY,
    reserved_requests integer NOT NULL DEFAULT 0 CHECK (reserved_requests >= 0)
);
ALTER TABLE supportloop.provider_budget ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON supportloop.provider_budget FROM PUBLIC, anon, authenticated;
