-- Optional bounded timing state; historical events are not rewritten or retimed.
ALTER TABLE supportloop.runs ADD COLUMN trace_clock jsonb NOT NULL DEFAULT '{}'
    CHECK (jsonb_typeof(trace_clock) = 'object' AND pg_column_size(trace_clock) <= 8192);
CREATE INDEX runs_trace_page_idx ON supportloop.runs(session_id,generation,created_at DESC,id DESC);
COMMENT ON COLUMN supportloop.runs.trace_clock IS 'Private process-scoped monotonic origin/span starts; never exported. At most 24 spans; clock mismatch makes durations unavailable.';
-- Existing runs/events remain private, RLS-enabled and cascade with session cleanup.
