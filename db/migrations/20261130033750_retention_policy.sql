-- Owner approved recurring deletion policy on November 29, 2026 (America/Chicago).
CREATE EXTENSION IF NOT EXISTS pg_cron WITH SCHEMA pg_catalog;
CREATE FUNCTION supportloop.cleanup_expired(p_batch integer DEFAULT 200) RETURNS jsonb
 LANGUAGE plpgsql SECURITY INVOKER SET search_path='' AS $$
 DECLARE n integer; c integer; p integer;
 BEGIN
 IF p_batch<1 OR p_batch>1000 THEN RAISE EXCEPTION 'Invalid cleanup batch'; END IF;
 WITH doomed AS (SELECT id FROM supportloop.sessions WHERE expires_at<=now() OR created_at<=now()-interval '7 days' ORDER BY expires_at FOR UPDATE SKIP LOCKED LIMIT p_batch), removed AS (DELETE FROM supportloop.sessions s USING doomed d WHERE s.id=d.id RETURNING s.id) SELECT count(*) INTO n FROM removed;
 WITH doomed AS (SELECT id FROM supportloop.identity_challenges WHERE expires_at<=now() ORDER BY expires_at FOR UPDATE SKIP LOCKED LIMIT p_batch), removed AS (DELETE FROM supportloop.identity_challenges s USING doomed d WHERE s.id=d.id RETURNING s.id) SELECT count(*) INTO c FROM removed;
 WITH doomed AS (SELECT id FROM supportloop.action_proposals WHERE status='pending' AND expires_at<=now() FOR UPDATE SKIP LOCKED LIMIT p_batch), changed AS (UPDATE supportloop.action_proposals p SET status='cancelled' FROM doomed d WHERE p.id=d.id RETURNING p.id) SELECT count(*) INTO p FROM changed;
 DELETE FROM supportloop.dispatch_minutes WHERE window_start<now()-interval '1 day';
 DELETE FROM supportloop.dispatch_budget WHERE day<(now() AT TIME ZONE 'America/Los_Angeles')::date-7;
 DELETE FROM supportloop.provider_budget WHERE day<(now() AT TIME ZONE 'America/Los_Angeles')::date-7;
 DELETE FROM supportloop.embedding_budget WHERE day<(now() AT TIME ZONE 'America/Los_Angeles')::date-7;
 DELETE FROM cron.job_run_details WHERE runid IN (SELECT r.runid FROM cron.job_run_details r JOIN cron.job j ON j.jobid=r.jobid WHERE j.jobname='supportloop-retention' AND r.end_time<now()-interval '7 days' ORDER BY r.end_time LIMIT p_batch);
 RETURN jsonb_build_object('sessions_deleted',n,'challenges_deleted',c,'proposals_invalidated',p);
 END $$;
REVOKE ALL ON FUNCTION supportloop.cleanup_expired(integer) FROM PUBLIC,anon,authenticated;
SELECT cron.schedule('supportloop-retention','*/5 * * * *','SELECT supportloop.cleanup_expired(200)');
