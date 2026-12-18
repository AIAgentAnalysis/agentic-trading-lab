ALTER TABLE evidence_passages
    ADD COLUMN vector_version TEXT NOT NULL DEFAULT 'd1-synthetic-v1';

ALTER TABLE evidence_passages
    ALTER COLUMN vector_version DROP DEFAULT;

CREATE INDEX evidence_passages_vector_version_idx
    ON evidence_passages (vector_version);
