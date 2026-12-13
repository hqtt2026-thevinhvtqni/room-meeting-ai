# Work 28 F02 — Ledger V2 contract delta audit

**Date:** 2026-12-14  
**Owner:** Co  
**Status:** STATIC SOURCE AUDIT — FINDINGS OPEN; NO PATCH; NO TEST EXECUTION.

## 1. Scope and evidence boundary

Inspected the Sandbox candidate `04_CODE/sandbox_upload_ledger_v2_store_candidate.py` and Ka's `03_ARCHITECTURE/KA_W28_F02_CANONICAL_LEDGER_V2_STORE_API_CONTRACT_20261208.md`. The source declares schema version 3. This report is limited to static comparison of the current candidate against the named contract. It is not a runtime, migration, concurrency or durability test.

## 2. Findings

### F02-HIGH-RECOVERY-API-01 — Required record_recovery API absent

**Contract:** Section 4 lists `record_recovery(...)` as a required public API to append a recovery audit event without changing lifecycle state.

**Source observation:** Full candidate source inspection found no `record_recovery` method. The store has `audit_rows` for reading, but no corresponding recovery append API.

**Impact:** Recovery helpers cannot satisfy the declared store contract through the required API. They may be bypassing the canonical ledger interface or be unable to persist recovery events atomically with their required metadata.

**Required action:** Implement only after the audit-v4 field contract and recovery event semantics are approved. Bind the recovery event to fresh operation-scoped recovery authorization; do not accept caller-asserted principal/grant data. Add tests proving audit append without lifecycle-state mutation and rollback on insert failure.

**Status:** OPEN / NOT PATCHED / NOT TESTED.

### F02-MED-IDENTITY-REPLAY-AUDIT-01 — Idempotent published-identity replay emits no audit row

**Source observation:** `record_published_identity` detects `existing == wanted` and immediately returns an idempotent success response. This return occurs before the audit insert later in the method.

**Impact:** The first identity bind is audited, but subsequent successful idempotent invocations are invisible in the append-only audit history. This weakens event completeness and makes replay/recovery activity harder to reconstruct. The contract addendum says the operation writes an append-only audit event in the same transaction; it does not explicitly exempt identical replay.

**Required action:** Ka should define whether every replay must append a distinct event or whether replay attempts are recorded by a separate recovery/replay event. Do not silently add a new event taxonomy before review. Test both first bind and identical replay, including transaction rollback.

**Status:** OPEN / CONTRACT CLARIFICATION REQUIRED.

### F02-HIGH-SCHEMA-VALIDATION-01 — Existing-schema compatibility check is incomplete

**Source observation:** `initialize_schema` checks the schema version, verifies that expected table names are a subset of existing tables, and verifies only selected required columns. It does not comprehensively validate existing column definitions, NOT NULL/CHECK/UNIQUE constraints, primary/foreign keys, indexes or append-only audit triggers before accepting the existing schema. It then relies on `CREATE TABLE/INDEX/TRIGGER IF NOT EXISTS`, which does not repair an incompatible pre-existing object with the same name.

**Impact:** A database with the expected names and selected columns but altered/missing constraints or triggers may pass the preflight and be treated as compatible even though the invariants assumed by the store are absent. This can undermine quota, chunk immutability, referential integrity or audit append-only guarantees.

**Required action:** Define a deterministic schema fingerprint/validation manifest for v3/v4, including column attributes, indexes, foreign keys, CHECK constraints and trigger definitions. Refuse any mismatch. Add adversarial fixtures with dropped triggers, altered constraints, missing foreign keys and same-name malformed tables. Do not migrate live or existing databases as part of this remediation.

**Status:** OPEN / NOT PATCHED / NOT TESTED.

## 3. Related observations retained

- `accept_chunk` inserts chunk metadata, advances cursor and appends audit in one SQLite transaction; source ordering is plausible but unexecuted.
- `transition_nonterminal` limits state pairs to UPLOADING→FINALIZING and UPLOADING→ABORTING, but accepts a caller-provided event string without a bounded event taxonomy. This should be normalized alongside the audit-v4 event/reason enums.
- The candidate's audit schema still lacks grant_id, revocation_epoch, old_state, new_state and reason_code as recorded in finding F02-HIGH-AUDIT-01.
- The existing SQLite source configuration uses WAL initialization, synchronous=FULL per connection, foreign keys, busy timeout and BEGIN IMMEDIATE. This is source evidence only, not proof of power-loss durability or multiprocess behavior.

## 4. Required next gates

1. Ka reviews audit-v4 fields, recovery API semantics, replay event policy and schema fingerprint requirements.
2. Xu/Vinh resolves ABORT terminal replay authorization policy against F03.
3. Co prepares isolated implementation and executable tests only after the above contract decisions.
4. Vi independently reviews and executes tests, including migration/adversarial schema fixtures.

## 5. Status

No source file or database was modified. No schema migration, compile, pytest, fault injection, crash/restart, concurrency test, Core authorization, MCP registration, runtime E2E, CI, deployment or release was performed.

**F02 remains PARTIAL / NOT VERIFIED. F01, F03 and F04 remain BLOCKED. Execution Gate CLOSED. Work 28 ACTIVE / INTEGRATION BLOCKED / NOT RELEASED.**
