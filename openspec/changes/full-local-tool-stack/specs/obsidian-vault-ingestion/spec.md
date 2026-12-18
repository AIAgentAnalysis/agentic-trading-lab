# Spec Delta

## Purpose

Lets the project use a local Obsidian Markdown folder as its secondary research brain while keeping the notes themselves under the owner's control and the database index derived and replaceable.

## ADDED Requirements

### Requirement: The Obsidian source is explicit and read only
The indexer SHALL read Markdown only from an explicitly configured vault subdirectory and SHALL NOT modify or remove source files.

#### Scenario: Index the project vault
- **GIVEN** the configured source is the project's WSL vault directory
- **WHEN** the indexer scans for Markdown notes
- **THEN** it reads only files beneath that directory
- **AND** it leaves every source file unchanged

### Requirement: Notes remain available without Obsidian running
The project SHALL treat local Markdown files as the source of truth and SHALL make note indexing independent of the Obsidian application process.

#### Scenario: Rebuild the derived index
- **GIVEN** the Obsidian application is closed
- **WHEN** the operator runs note ingestion
- **THEN** the indexer can rebuild or refresh the database index from the configured Markdown files
- **AND** it does not require an Obsidian plugin or account

### Requirement: Note provenance is retained in retrieval
The note index SHALL retain each source path, stable evidence identifier, revision information, and ingestion metadata so a result can be traced back to its Markdown file.

#### Scenario: Open a retrieved note
- **WHEN** a permitted note is returned by retrieval
- **THEN** the result includes its source path and revision metadata
- **AND** the indexed text can be traced to its unchanged source file

### Requirement: Hosted model enrichment is opt in
The note indexer SHALL provide full-text retrieval without a hosted model and SHALL call an embedding or language-model provider only when an operator explicitly configures an approved route.

#### Scenario: Index notes without model credentials
- **WHEN** the indexer runs with no model provider configured
- **THEN** full-text search remains available
- **AND** no note content is sent outside the local machine
