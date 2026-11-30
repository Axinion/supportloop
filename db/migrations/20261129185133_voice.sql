ALTER TABLE supportloop.sessions ADD COLUMN voice_epoch uuid NOT NULL DEFAULT gen_random_uuid();
ALTER TABLE supportloop.runs ADD COLUMN voice_metrics jsonb NOT NULL DEFAULT '{}';
ALTER TABLE supportloop.action_proposals
 ADD COLUMN confirmation_version integer,
 ADD COLUMN confirmation_mode text CHECK(confirmation_mode IN ('chat','voice'));
UPDATE supportloop.action_proposals p SET confirmation_version=r.version+1,confirmation_mode=r.mode FROM supportloop.runs r WHERE r.id=p.run_id;
