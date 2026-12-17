# Offline starter specification

## Purpose

Define what a fresh checkout of the paper-trading guide provides on Windows
and Linux without any development assistant, data subscription or backend.

## Requirements

### Requirement: Portable offline guide

The starter SHALL display the guide and its fictional examples from local
files without a server, network, private datasets, credentials or AI model.

#### Scenario: Trace the Windows plan without deploying services

- **GIVEN** a local checkout without a running backend
- **WHEN** the operator opens `docs/windows-pc.html` and advances through all six steps
- **THEN** the diagram distinguishes today's browser-only release from the planned services
- **AND** the fictional trade is skipped at step 4 and shows INR 0 realised profit at step 6
- **AND** restarting returns to step 1 and the offline guide link opens the local explorer
- **AND** the walkthrough makes no network calls, starts no services and changes no files

#### Scenario: Inspect the workflow from a clean checkout

- **GIVEN** a Windows or Linux browser with JavaScript enabled and no network
- **WHEN** the operator opens `docs/lab-explorer.html`, selects System map, switches from One system to Daily loop, advances once and resets
- **THEN** Start here is the initial page and the loop moves from step 1 to 2 and back to 1
- **AND** the guide makes no external request and leaves the checkout unchanged

#### Scenario: Choose deployment instructions

- **WHEN** the operator switches between Windows, Windows with WSL2 and Linux in Deployment
- **THEN** the guide shows the selected host's local opening instructions
- **AND** it distinguishes the available offline guide from future services without installing or starting anything

#### Scenario: Choose tools for a host without Docker

- **WHEN** the operator opens Tool guide before provisioning the target PC
- **THEN** the comparison distinguishes browser and Git checks from the planned Docker-first services and native desktop tools
- **AND** it shows where Node-RED runs without Docker and distinguishes its job from LangGraph, LangChain and Obsidian
- **AND** Deployment links to a blank report that can be filled separately without modifying the verified release

#### Scenario: Inspect the planned retrieval path offline

- **WHEN** the operator opens Second brain with no embedding or language-model provider
- **THEN** the guide explains the availability cutoff, text search, optional vector search and separately permitted generation
- **AND** the example still works locally without reading a private vault or contacting a model

#### Scenario: Explore all tool connections without activating a provider

- **WHEN** the operator opens Connections and switches the preview from Node-RED to n8n
- **THEN** the diagram shows one scheduler calling the same FastAPI worker, independently of the optional development gateway
- **AND** selecting a provider API illustrates only that route, while native access or a chat-only plan shows no gateway connection
- **AND** every tool directory entry is represented in the detailed diagrams, including alternatives and excluded providers
- **AND** opening and closing OmniRoute details needs no account and creates no network request

### Requirement: Paper-only evidence

The starter SHALL distinguish an unavailable forecast from a completed
fictional trade and SHALL NOT submit an order or require a broker account.

#### Scenario: Mandatory evidence is late

- **WHEN** the operator selects the Decision replay example with a 09:10 arrival after the 09:00 IST cutoff
- **THEN** the illustration records no forecast, opens no position and leaves virtual cash unchanged

#### Scenario: Verify the independent journal example

- **GIVEN** INR 100,000 cash and no shares
- **WHEN** the operator checks the example buying ten shares at INR 500 and selling at INR 502 with INR 12 charged on each leg
- **THEN** the example shows INR 94,988 and ten shares after entry
- **AND** it ends with INR 99,996, no shares and a net loss of INR 4
