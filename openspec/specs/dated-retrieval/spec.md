# dated-retrieval Specification

## Purpose

Defines point-in-time retrieval of approved fictional research notes and settled paper cases, with permission and availability checks applied before ranking. Results preserve evidence provenance and are returned without model-generated interpretation.

## Requirements

### Requirement: Retrieval returns traceable evidence
A retrieval request SHALL return eligible passages with stable evidence IDs and source, revision, and availability metadata sufficient to trace each result to its fixture.

#### Scenario: Matching evidence is found
- **WHEN** a query matches eligible note content
- **THEN** the result includes the evidence ID, passage, source, revision, and availability timestamp

### Requirement: Retrieval enforces access and approval filters
Retrieval SHALL exclude drafts and evidence the requesting role is not permitted to read before any result ranking is performed.

#### Scenario: Draft and restricted evidence match
- **GIVEN** a draft note and a restricted note match the query
- **WHEN** a role without restricted access requests evidence
- **THEN** neither note appears in results

#### Scenario: Authorized role requests restricted evidence
- **GIVEN** a restricted note is approved and the requesting role is authorized
- **WHEN** that role requests matching evidence
- **THEN** the note may appear if it passes the remaining eligibility filters

### Requirement: Market cutoffs use Asia/Kolkata
A market session date and local cutoff time SHALL be combined in the Asia/Kolkata timezone before point-in-time evidence filtering.

#### Scenario: Session cutoff is interpreted as IST
- **GIVEN** session 2026-12-17 and cutoff 09:00
- **WHEN** the retrieval cutoff is constructed
- **THEN** it represents 09:00 Asia/Kolkata on that session date

### Requirement: Retrieval applies point-in-time availability and revision rules
Evidence SHALL be eligible only when its publication, receipt, and availability conditions are satisfied strictly before the requested cutoff; superseded revisions SHALL follow the as-of revision state at that cutoff.

#### Scenario: 09:00 IST cutoff
- **GIVEN** an approved note available at 08:45 IST and another available at 09:00 IST
- **WHEN** evidence is requested as of 09:00 IST
- **THEN** the 08:45 note is eligible and the 09:00 note is excluded

#### Scenario: Later correction does not rewrite an earlier view
- **GIVEN** a note has an original revision and a correction published after the requested cutoff
- **WHEN** evidence is requested as of a time before the correction
- **THEN** the original revision is returned and the later correction is excluded

### Requirement: Retrieval includes only settled cases available by cutoff
Paper cases SHALL be searchable only after settlement and only from the time their outcome became available.

#### Scenario: Unsettled case matches
- **GIVEN** a matching paper case has no settled outcome by the requested cutoff
- **WHEN** evidence is requested
- **THEN** the case is excluded

#### Scenario: Settled case is available at cutoff
- **GIVEN** a matching paper case settled before the requested cutoff
- **WHEN** evidence is requested
- **THEN** the settled case may appear if it passes access and revision filters

### Requirement: Retrieval filters by issuer and trading horizon
Every retrieval request SHALL filter candidates by the requested issuer and trading horizon before full-text or vector ranking.

#### Scenario: Similar evidence belongs to another issuer or horizon
- **GIVEN** matching eligible notes exist for another issuer or trading horizon
- **WHEN** a request names a specific issuer and horizon
- **THEN** notes outside either requested value are excluded from text and vector results

### Requirement: Exact evidence identifiers can be selected
When a request supplies an evidence ID, retrieval SHALL return matches for that exact ID only.

#### Scenario: Exact evidence ID is requested
- **GIVEN** multiple eligible passages match the query
- **WHEN** the request supplies one evidence ID
- **THEN** results contain only passages whose evidence ID exactly equals that value

### Requirement: Text and vector retrieval use the same eligibility filters
Full-text and vector matches SHALL use the same issuer, horizon, exact-ID, access, approval, revision, availability, settlement, and vector-version filters before their ranked results are combined.

#### Scenario: Ineligible vector match outranks an eligible note
- **GIVEN** an ineligible note has a stronger vector match than an eligible note
- **WHEN** a vector or combined retrieval request runs
- **THEN** the ineligible note is excluded before ranking, the eligible note can be returned, and the result identifies the synthetic vector version

### Requirement: Retrieval is read-only and does not call a model
A retrieval request SHALL only search and return stored evidence; it SHALL NOT modify ledger or evidence records or send content to an external model.

#### Scenario: Search completes offline
- **WHEN** a retrieval query runs with external network access unavailable
- **THEN** eligible evidence is returned from local storage without writes or model-generated text
