-- Creation retries remain bound to their original input after scenario switches.
ALTER TABLE supportloop.sessions ADD COLUMN creation_scenario_id text;
UPDATE supportloop.sessions SET creation_scenario_id = scenario_id;
ALTER TABLE supportloop.sessions ALTER COLUMN creation_scenario_id SET NOT NULL;
ALTER TABLE supportloop.sessions ADD CONSTRAINT sessions_creation_scenario_check
    CHECK (creation_scenario_id IN ('D01','D02','D03','D04','D05','D06'));
