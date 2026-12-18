# paper-ledger Specification

## Purpose

Defines the durable, paper-only ledger and run behavior for the offline worker. It preserves the existing deterministic simulator while making PostgreSQL persistence, recovery, and deployment observable and testable.

## Requirements

### Requirement: PostgreSQL is the operational ledger
The Compose worker SHALL require its configured PostgreSQL database and SHALL fail clearly when that database is unavailable. It SHALL NOT silently fall back to SQLite.

#### Scenario: PostgreSQL configuration is missing
- **WHEN** the operational worker starts without its required database configuration
- **THEN** startup fails with an actionable error
- **AND** no SQLite database or ledger is created

#### Scenario: PostgreSQL is unavailable
- **WHEN** the worker cannot connect to the configured PostgreSQL service
- **THEN** the run fails before any ledger event is written

### Requirement: Run results preserve request identity and event keys
The worker SHALL persist and return run ID, book, session, cutoff, snapshot hash, settlement status, balances, holdings, costs, and each event's stable economic key.

#### Scenario: Snapshot and event identities survive restart
- **GIVEN** a request includes a snapshot hash and settles successfully
- **WHEN** the same run is read after a worker restart
- **THEN** the request identity, snapshot hash, reconciled balances and costs, and stable event keys match the committed result

### Requirement: Paper settlement preserves exact accounting
A valid fully funded round trip SHALL write a reconciled paper result with exact INR amounts, zero remaining shares, and no live order.

#### Scenario: Fictional round trip settles
- **GIVEN** INR 100,000, ten shares, a INR 500 buy, a INR 502 sell, and INR 12 charges on each leg
- **WHEN** the worker settles the paper run
- **THEN** entry leaves INR 94,988 and ten shares
- **AND** settlement leaves INR 99,996, zero shares, INR 20 gross profit, INR 24 charges, and INR 4 net loss
- **AND** exactly two paper events exist

#### Scenario: Entry is not fully funded
- **WHEN** starting cash is less than the buy outlay plus entry charges
- **THEN** the run is rejected
- **AND** balances and ledger events remain unchanged

### Requirement: Identical retries return the original settlement
Replaying the same run ID and canonical inputs SHALL return the original settled result and SHALL NOT create additional ledger events.

#### Scenario: Concurrent and post-restart retry
- **GIVEN** two callers submit the same request concurrently or after a worker restart
- **WHEN** both requests complete
- **THEN** both receive the same settled result
- **AND** the ledger contains exactly the original two events

### Requirement: Conflicting run identities are rejected
The worker SHALL reject changed canonical inputs for an existing run ID and SHALL reject an economic event key already committed under another run ID.

#### Scenario: Same run ID has changed inputs
- **GIVEN** a run ID already has a committed result
- **WHEN** the same ID is submitted with changed inputs
- **THEN** the worker returns a conflict and preserves the original result and events

#### Scenario: Economic event key is reused
- **GIVEN** a committed event uses the same book, session, instrument, decision, and fill sequence
- **WHEN** another run ID attempts to commit that key
- **THEN** the worker returns a conflict and writes no events for the second run

### Requirement: Ledger writes are atomic and recoverable
A failed or interrupted settlement SHALL leave either the complete committed run or no partial ledger state; retrying the same request SHALL recover to one complete settlement.

#### Scenario: Failure during event persistence
- **GIVEN** a database failure occurs after an event insert but before settlement commits
- **WHEN** the transaction is rolled back and the same request is retried
- **THEN** balances, run state, checkpoints, and events contain one complete settlement only

### Requirement: Schema migrations are ordered and recorded
Database schema changes SHALL run as ordered, recorded migrations and SHALL be safe to re-run without changing committed paper results.

#### Scenario: Migration retry
- **GIVEN** an empty PostgreSQL database
- **WHEN** all migrations run twice
- **THEN** each migration is recorded once
- **AND** the ledger schema is usable with no duplicate migration effects

### Requirement: Compose storage remains private and durable
The D1 Compose release SHALL use one worker image and one private PostgreSQL service with pgvector enabled and persistent storage. It SHALL expose no public service port and SHALL start no HTTP service or scheduler.

#### Scenario: Compose worker restarts
- **GIVEN** the worker and database have committed a paper run
- **WHEN** the worker is stopped and started again while the database volume is retained
- **THEN** the run, balances, checkpoints, and stable event keys remain available

#### Scenario: No public service is configured
- **WHEN** the D1 Compose stack is inspected
- **THEN** PostgreSQL is reachable only on the private Compose network
- **AND** no host port, HTTP listener, or scheduler is enabled
