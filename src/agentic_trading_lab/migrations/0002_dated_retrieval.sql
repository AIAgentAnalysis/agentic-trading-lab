CREATE EXTENSION vector;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'd1_ledger_role') THEN
        CREATE ROLE d1_ledger_role NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'd1_retrieval_role') THEN
        CREATE ROLE d1_retrieval_role NOLOGIN;
    END IF;
END
$$;

CREATE TABLE evidence_documents (
    revision_id TEXT PRIMARY KEY,
    evidence_id TEXT NOT NULL,
    supersedes_revision_id TEXT REFERENCES evidence_documents(revision_id),
    source_path TEXT NOT NULL,
    title TEXT NOT NULL,
    publication_status TEXT NOT NULL CHECK (publication_status IN ('approved', 'draft')),
    access_roles TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    published_at TIMESTAMPTZ NOT NULL,
    received_at TIMESTAMPTZ NOT NULL,
    available_from TIMESTAMPTZ NOT NULL,
    evidence_type TEXT NOT NULL CHECK (evidence_type IN ('note', 'settled_case')),
    settlement_status TEXT CHECK (settlement_status IS NULL OR settlement_status IN ('settled', 'unsettled')),
    settled_at TIMESTAMPTZ,
    document_sha256 CHAR(64) NOT NULL,
    CHECK (evidence_type <> 'settled_case' OR settlement_status IS NOT NULL),
    CHECK (settlement_status <> 'settled' OR settled_at IS NOT NULL)
);

CREATE INDEX evidence_documents_id_idx ON evidence_documents (evidence_id);
CREATE INDEX evidence_documents_available_idx ON evidence_documents (available_from);

CREATE TABLE evidence_passages (
    passage_id TEXT PRIMARY KEY,
    revision_id TEXT NOT NULL REFERENCES evidence_documents(revision_id),
    heading TEXT NOT NULL,
    passage TEXT NOT NULL,
    search_vector TSVECTOR GENERATED ALWAYS AS
        (to_tsvector('english', coalesce(heading, '') || ' ' || coalesce(passage, ''))) STORED,
    synthetic_embedding VECTOR(3) NOT NULL
);

CREATE INDEX evidence_passages_fts_idx
    ON evidence_passages USING GIN (search_vector);
CREATE INDEX evidence_passages_vector_idx
    ON evidence_passages USING hnsw (synthetic_embedding vector_cosine_ops);

GRANT USAGE ON SCHEMA public TO d1_ledger_role, d1_retrieval_role;
GRANT SELECT, INSERT ON runs, ledger_events, run_checkpoints TO d1_ledger_role;
GRANT USAGE, SELECT ON SEQUENCE ledger_events_id_seq, run_checkpoints_id_seq TO d1_ledger_role;
GRANT SELECT ON evidence_documents, evidence_passages TO d1_retrieval_role;
REVOKE ALL ON runs, ledger_events, run_checkpoints, model_pointers FROM d1_retrieval_role;

GRANT d1_ledger_role TO d1_ledger_login;
GRANT d1_retrieval_role TO d1_retrieval_login;
