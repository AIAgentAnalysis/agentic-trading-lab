ALTER TABLE evidence_documents
    ADD COLUMN issuer_id TEXT NOT NULL DEFAULT 'FIC-ISSUER-01';

ALTER TABLE evidence_documents
    ADD COLUMN trading_horizon TEXT NOT NULL DEFAULT 'next_session';

ALTER TABLE evidence_documents
    ALTER COLUMN issuer_id DROP DEFAULT;

ALTER TABLE evidence_documents
    ALTER COLUMN trading_horizon DROP DEFAULT;
