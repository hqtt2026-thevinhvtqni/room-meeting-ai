# Work 28 F02 — Ledger V2 audit provenance and lifecycle consistency review

**Date:** 2026-12-14  
**Owner:** Co  
**Scope:** Static source comparison of Ledger V2 store candidate, lifecycle bridge, chunk/abort/finalize recovery candidates against Ka's F02 contracts and Vi's transaction addendum.  
**Status:** FINDINGS RECORDED — NO SCHEMA MIGRATION / NO EXECUTION.

## F02-HIGH-AUDIT-01 — Ledger audit omits required authorization and transition provenance

Ka's `KA_W28_F02_CANONICAL_LEDGER_V2_STORE_API_CONTRACT_20261208.md` requires audit records to include actor/principal, upload ID, old/new state, reason, grant ID, revocation epoch and timestamp; never credentials, raw bytes or exception text.

The inspected `sandbox_upload_ledger_v2_store_candidate.py` defines audit columns:
- sequence, event, object_id, principal_id, canonical_work_id,
- destination, byte_count, digest, outcome, created_at.

Its `_audit()` inserts only those fields. The schema and call sites do not persist grant_id, revocation_epoch, old_state, new_state or a dedicated reason field in audit rows. Some values may be inferable from the current session row or event name, but that is not an immutable audit record of the exact authority tuple and transition.

**Impact:** after grant rotation/revocation or later state changes, audit evidence cannot independently establish which grant/revocation epoch authorized a lifecycle operation or the exact old→new transition and reason. This weakens forensic traceability and review of revoke-vs-finalize disputes.

**Required remediation design (not applied):**
1. Define an append-only audit event schema with explicit nullable `grant_id`, `revocation_epoch`, `old_state`, `new_state`, `reason_code` and timestamp; retain principal, canonical Work, object ID and event.
2. Ensure every lifecycle transaction writes the exact authority tuple that was freshly authorized under the stable lock. Never copy caller-supplied identity as trusted actor.
3. For BEGIN intent events, persist the authorized grant/revocation tuple from the PREPARED intent.
4. For CHUNK, FINALIZE, ABORT and recovery events, bind the immutable event to the exact session grant/revocation epoch and state transition.
5. Schema version/migration must refuse incompatible DBs, preserve append-only semantics, and be reviewed by Ka before implementation. Add migration, rollback, atomicity and audit-completeness tests.

## Other consistency observations

### F02-OBS-CHUNK-01 — CHUNK ordering is conservative at source level
The candidate validates fixed chunk geometry, obtains fresh authorization under the upload lock, verifies staging identity, flushes bytes before committing cursor/chunk/audit in one SQLite transaction, and checks identical replay bytes. A post-flush/pre-commit crash leaves an uncommitted tail intended to be truncated on retry. No fault-injection or multiprocess execution proves this.

### F02-OBS-LEDGER-01 — SQLite durability configuration matches the contract at source level
The store sets WAL during schema initialization, synchronous=FULL on each connection, foreign keys and busy timeout, and uses BEGIN IMMEDIATE for mutations. This is source inspection only; no actual SQLite database or power-loss test was run.

### F02-OBS-RECOVERY-01 — Earlier false-absence remediation remains a candidate
ABORT/FINALIZE recovery v3 no longer swallows FileNotFoundError around staging-parent context entry. Parent-open failure propagates; only exact leaf ENOENT under opened parent maps to absence. This remains dependent on F01 protected namespace and is not executed.

### F02-OBS-IDEMPOTENCY-01 — ABORT terminal replay bypasses fresh authorization
`abort_handle_upload_v2` returns an idempotent ABORTED result before invoking `authorize_abort`. This may expose upload-state information to a caller whose grant has been revoked. The F02 contract says reload and freshly authorize under the lock; F03 must clarify whether terminal replay is an authorized read/status operation or must also be denied after revocation. Conservative remediation is to require fresh authorization before returning any upload-specific state, unless the approved contract explicitly permits a non-sensitive opaque acknowledgement.

## Required next actions
1. Ka reviews audit provenance schema and decides the minimal immutable event fields before any schema bump.
2. Xu/Vinh resolves terminal ABORT replay semantics against F03 revocation policy.
3. Co prepares a schema-v4 isolated candidate only after the audit field contract is accepted; no migration to any live DB.
4. Add executable tests for event completeness, exact grant/epoch binding, old/new states, revoke-before-operation, revoke-during-finalize serialization, duplicate replay, transaction rollback and append-only enforcement.
5. Vi independently verifies audit provenance and transaction behavior after execution evidence exists.

## Evidence boundary
- Static source readback only.
- No schema changes, database creation/migration, Python compile, pytest, fault injection, SQLite runtime, crash/power-loss, concurrency, Core live authorization, MCP tools/list, Windows test, CI, deployment or release.
- No PASS claimed.
- F01 BLOCKED; F02 PARTIAL / NOT VERIFIED; F03 BLOCKED; F04 BLOCKED; W10 NOT CONNECTED / NOT EXECUTED. Work28 ACTIVE / INTEGRATION BLOCKED / NOT RELEASED; Execution Gate CLOSED.
