DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='d1_vault_index_role') THEN
        CREATE ROLE d1_vault_index_role NOLOGIN;
    END IF;
END
$$;
CREATE TABLE vault_note_index(
    vault_id TEXT NOT NULL,
    note_id TEXT NOT NULL,
    source_path TEXT NOT NULL,
    revision_id CHAR(64) NOT NULL,
    source_sha256 CHAR(64) NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    search_vector TSVECTOR GENERATED ALWAYS AS
      (to_tsvector('english',coalesce(title,'')||' '||coalesce(content,''))) STORED,
    is_present BOOLEAN NOT NULL DEFAULT TRUE,
    indexed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY(vault_id,note_id),
    UNIQUE(vault_id,source_path),
    CHECK(vault_id<>''),
    CHECK(source_path<>''),
    CHECK(revision_id ~ '^[0-9a-f]{64}$'),
    CHECK(source_sha256 ~ '^[0-9a-f]{64}$')
);
CREATE INDEX vault_note_index_fts_idx ON vault_note_index USING GIN(search_vector);
CREATE INDEX vault_note_index_path_idx ON vault_note_index(vault_id,is_present,source_path);
GRANT USAGE ON SCHEMA public TO d1_vault_index_role;
GRANT SELECT,INSERT,UPDATE ON vault_note_index TO d1_vault_index_role;
GRANT SELECT ON vault_note_index TO d1_retrieval_role;
GRANT d1_vault_index_role TO d1_vault_index_login;
