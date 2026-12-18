# Spec Delta

## Purpose

Defines how the local development and operations services are started and connected while keeping paper trading, experimentation, monitoring, and optional model access within separate trust boundaries.

## ADDED Requirements

### Requirement: Local tool services stay private
The service stack SHALL keep administrative interfaces and service endpoints on loopback or on a private container network, with credentials kept in local secret files.

#### Scenario: Start the local service stack
- **WHEN** the operator starts the documented service profiles on the WSL host
- **THEN** browser interfaces bind only to loopback addresses
- **AND** the database has no host-published port
- **AND** the worker API is published only on loopback for documented local requests
- **AND** the services read credentials from local secret files

### Requirement: Workflow scheduling requires explicit enablement
The workflow service SHALL provide one scheduler and SHALL start with all recurring schedules disabled.

#### Scenario: Start with schedules disabled
- **WHEN** the workflow service starts for the first time or after a restart
- **THEN** it exposes a manual run action
- **AND** it does not start any recurring paper run until the operator enables one

### Requirement: Paper runs use the tested worker API
The workflow service SHALL submit paper runs through the Python worker API and SHALL report each run's durable status.

#### Scenario: Submit and retry a manual run
- **WHEN** the operator submits a run through the workflow service and repeats the same run identifier and inputs
- **THEN** the worker returns the original settled result
- **AND** the ledger contains no duplicate events

### Requirement: Experiment records are separate from the ledger
The experiment service SHALL store model and replay parameters, metrics, and artifacts separately from paper balances and ledger events.

#### Scenario: Record a replay experiment
- **WHEN** the worker records an experiment result
- **THEN** the experiment service stores its parameters, metrics, and artifact references
- **AND** recording it does not grant the experiment service permission to modify paper ledger rows

### Requirement: Review and monitoring are read only
The review and monitoring services SHALL consume approved read-only views and operational metrics without writing paper decisions or ledger events.

#### Scenario: Review a paper run
- **WHEN** an operator views a settled run in the dashboard
- **THEN** the dashboard displays its status, balances, costs, and evidence provenance
- **AND** dashboard actions cannot create or alter a paper run

### Requirement: Model routing remains an optional development service
The model gateway SHALL be isolated from the paper execution path and SHALL call only providers explicitly configured by the operator.

#### Scenario: Gateway has no configured provider
- **WHEN** the development gateway starts without provider credentials
- **THEN** it makes no provider requests
- **AND** the paper worker continues to run without the gateway
