CREATE TABLE supportloop.knowledge_chunks (
 id text NOT NULL, version integer NOT NULL CHECK (version>0), section text NOT NULL,
 title text NOT NULL, topic text NOT NULL, tier text NOT NULL CHECK (tier IN ('public','Pro','Enterprise')),
 effective_from date NOT NULL, effective_to date, precedence integer NOT NULL,
 text text NOT NULL, keywords text NOT NULL, checksum text NOT NULL,
 corpus_version text NOT NULL, embedding_model text NOT NULL CHECK (embedding_model='gemini-embedding-001'),
 embedding extensions.vector(768) NOT NULL,
 search tsvector GENERATED ALWAYS AS (to_tsvector('english',title || ' ' || keywords || ' ' || text)) STORED,
 PRIMARY KEY(id,version,section), CHECK(effective_to IS NULL OR effective_to>effective_from)
);
CREATE INDEX knowledge_search_idx ON supportloop.knowledge_chunks USING gin(search);
CREATE INDEX knowledge_access_idx ON supportloop.knowledge_chunks(tier,effective_from);
ALTER TABLE supportloop.knowledge_chunks ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON supportloop.knowledge_chunks FROM PUBLIC,anon,authenticated;
CREATE TABLE supportloop.embedding_budget(day date PRIMARY KEY,reserved_requests integer NOT NULL CHECK(reserved_requests>=0));
ALTER TABLE supportloop.embedding_budget ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON supportloop.embedding_budget FROM PUBLIC,anon,authenticated;
ALTER TABLE supportloop.runs DROP CONSTRAINT runs_response_kind_check;
ALTER TABLE supportloop.runs ADD CONSTRAINT runs_response_kind_check CHECK(response_kind IN ('model','policy_hold','grounded'));
ALTER TABLE supportloop.runs ADD COLUMN grounding jsonb NOT NULL DEFAULT '{}';
ALTER TABLE supportloop.messages ADD COLUMN citations jsonb NOT NULL DEFAULT '[]';
