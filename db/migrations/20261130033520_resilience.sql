CREATE TABLE supportloop.dispatch_budget (
 day date PRIMARY KEY,total_calls integer NOT NULL DEFAULT 0,text_calls integer NOT NULL DEFAULT 0,
 embedding_calls integer NOT NULL DEFAULT 0,embedding_items_known integer NOT NULL DEFAULT 0,
 legacy_embedding_calls integer NOT NULL DEFAULT 0,
 CHECK(total_calls>=0 AND text_calls>=0 AND embedding_calls>=0 AND embedding_items_known>=0)
);
INSERT INTO supportloop.dispatch_budget(day,total_calls,text_calls,embedding_calls,legacy_embedding_calls)
 SELECT coalesce(t.day,e.day),coalesce(t.reserved_requests,0)+coalesce(e.reserved_requests,0),coalesce(t.reserved_requests,0),coalesce(e.reserved_requests,0),coalesce(e.reserved_requests,0)
 FROM supportloop.provider_budget t FULL JOIN supportloop.embedding_budget e ON t.day=e.day;
CREATE TABLE supportloop.dispatch_minutes (window_start timestamptz PRIMARY KEY,calls integer NOT NULL DEFAULT 0 CHECK(calls>=0));
ALTER TABLE supportloop.dispatch_budget ENABLE ROW LEVEL SECURITY;
ALTER TABLE supportloop.dispatch_minutes ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON supportloop.dispatch_budget,supportloop.dispatch_minutes FROM PUBLIC,anon,authenticated;
CREATE FUNCTION supportloop.reserve_dispatch(p_kind text,p_limit integer,p_kind_limit integer,p_items integer DEFAULT 0,p_now timestamptz DEFAULT now()) RETURNS text
 LANGUAGE plpgsql SECURITY INVOKER SET search_path='' AS $$
 DECLARE d date:=(p_now AT TIME ZONE 'America/Los_Angeles')::date; w timestamptz:=date_trunc('minute',p_now); b supportloop.dispatch_budget%ROWTYPE; m integer;
 BEGIN
 IF p_kind NOT IN ('text','embedding') OR p_items<0 OR p_items>32 OR (p_kind='embedding' AND p_items=0) THEN RAISE EXCEPTION 'Invalid dispatch reservation'; END IF;
 INSERT INTO supportloop.dispatch_budget(day) VALUES(d) ON CONFLICT DO NOTHING;
 SELECT * INTO b FROM supportloop.dispatch_budget WHERE day=d FOR UPDATE;
 IF b.total_calls>=least(100,greatest(1,p_limit)) OR (CASE WHEN p_kind='text' THEN b.text_calls ELSE b.embedding_calls END)>=least(100,greatest(1,p_kind_limit)) THEN RETURN 'day_limit'; END IF;
 INSERT INTO supportloop.dispatch_minutes(window_start) VALUES(w) ON CONFLICT DO NOTHING;
 SELECT calls INTO m FROM supportloop.dispatch_minutes WHERE window_start=w FOR UPDATE;
 IF m>=6 THEN RETURN 'minute_limit'; END IF;
 UPDATE supportloop.dispatch_minutes SET calls=calls+1 WHERE window_start=w;
 UPDATE supportloop.dispatch_budget SET total_calls=total_calls+1,text_calls=text_calls+CASE WHEN p_kind='text' THEN 1 ELSE 0 END,embedding_calls=embedding_calls+CASE WHEN p_kind='embedding' THEN 1 ELSE 0 END,embedding_items_known=embedding_items_known+p_items WHERE day=d;
 IF p_kind='text' THEN
 INSERT INTO supportloop.provider_budget VALUES(d,1) ON CONFLICT(day) DO UPDATE SET reserved_requests=supportloop.provider_budget.reserved_requests+1;
 ELSE
 INSERT INTO supportloop.embedding_budget VALUES(d,1) ON CONFLICT(day) DO UPDATE SET reserved_requests=supportloop.embedding_budget.reserved_requests+1;
 END IF;
 RETURN 'reserved';
 END $$;
REVOKE ALL ON FUNCTION supportloop.reserve_dispatch(text,integer,integer,integer,timestamptz) FROM PUBLIC,anon,authenticated;
