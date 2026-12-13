-- Review and stop the app before an actual rollback. Historical events stay intact.
DROP INDEX supportloop.runs_trace_page_idx;
ALTER TABLE supportloop.runs DROP COLUMN trace_clock;
-- Optional additive trace metadata in existing event envelopes is harmless to old clients.
