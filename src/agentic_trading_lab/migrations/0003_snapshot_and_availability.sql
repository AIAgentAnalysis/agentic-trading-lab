ALTER TABLE runs
    ADD COLUMN snapshot_hash TEXT;

ALTER TABLE evidence_documents
    ADD CONSTRAINT evidence_availability_order
    CHECK (available_from >= published_at AND available_from >= received_at);

ALTER TABLE evidence_documents
    ADD CONSTRAINT evidence_settlement_availability_order
    CHECK (
        evidence_type <> 'settled_case'
        OR settlement_status <> 'settled'
        OR settled_at <= available_from
    );
