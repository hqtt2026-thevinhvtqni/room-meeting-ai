# Work 28 — F03 dedicated upload capability and transactional permit design

**Date:** 2026-12-14 (GMT+07:00)  
**Work:** 28 / MCP-8020-TOOLING-PLATFORM  
**Branch:** xu/w28-f02-integration-candidate-20261214  
**Classification:** DESIGN / SOURCE-TRACED / NOT IMPLEMENTED / NOT APPROVED FOR RUNTIME

## 1. Source trace

Read from canonical branch `work/28-mcp-tooling-platform`:

| Source | Blob SHA | Observation |
|---|---|---|
| `core/execution_authority/authority.py` | `bfb052fed0fde69767dd219f17a0b14ae6383560` | Generic Work/purpose grant; no upload capability, mapping/version, byte/quota limits or one-time finalize permit. |
| `core/execution_authority/store.py` | `a628dc578c68c05bb875318d1b74528b26f0e4eb` | Append-only JSONL append + fsync, read/get/records; no transaction, compare-and-swap, uniqueness constraint across processes or atomic consume operation. |
| `core/execution_authority/http_server.py` | `6363c277ce410d3f5465f449b730199e06e5024c` | Routes only generic `execution-grants` and `execution-runs`; runs as a separate authority server configured on port 8001, not evidence of an upload route mounted in Core :8000. |

The JSONL store is suitable for append-only history, but it does not provide the atomic conditional update needed to consume a one-time FINALIZE permit under concurrent callers. Do not emulate single-use semantics with a read-then-append sequence.

## 2. Dedicated capability contract

Capability identifier: `sandbox.file.upload`.

The issuer must derive the principal from Core-authenticated service credentials, never from MCP tool arguments. Issuance must require:
- enrolled service identity authentication;
- identity allowed for the canonical Work;
- exact destination and mapping ID/version from a Core-owned Work upload policy;
- policy version and current revocation epoch;
- maximum per-file bytes, maximum reserved bytes and maximum active uploads;
- expiry and unique grant ID.

Every BEGIN, CHUNK, FINALIZE, ABORT and recovery authorization must re-read the grant and current policy and compare:
- authenticated principal;
- canonical Work;
- capability;
- destination;
- mapping ID and immutable mapping version;
- policy version and revocation epoch;
- expiry and current state;
- requested byte count against the grant limit.

A generic execution grant or caller-provided `authorized=true` is not an upload capability.

## 3. Transactional state and one-time FINALIZE permit

Use a dedicated transactional store for upload-capability state, not a non-atomic read/append pattern on the current JSONL store. Candidate implementation may use SQLite with `BEGIN IMMEDIATE`, `foreign_keys=ON`, `busy_timeout`, `synchronous=FULL` and an append-only audit-event table. Runtime database path, filesystem permissions and backup/recovery policy remain deployment requirements.

Minimum logical records:
- Upload grants: principal, Work, capability, destination, mapping ID/version, limits, expiry, policy version, revocation epoch, token hash and current state.
- Upload reservations: upload ID, grant ID, destination, expected bytes/SHA-256 and ACTIVE/COMPLETED/ABORTED state.
- Finalize permits: permit ID, grant ID, upload ID, exact destination, byte count, expected SHA-256, token hash, expiry and ISSUED/CONSUMED state; unique permit per grant/upload.
- Append-only audit events: grant, principal, Work, upload ID, destination, byte count, SHA-256, operation and outcome.

FINALIZE sequence:
1. Revalidate the grant and exact upload binding against current Core policy.
2. Issue a single-use permit bound to upload ID, destination, exact byte count and expected SHA-256.
3. Consume it with one atomic conditional transaction (`ISSUED → CONSUMED`); a concurrent/replayed consume must fail.
4. Only the trusted server-side upload handler may pass the consumed permit to the publication path.
5. If a crash occurs after permit consumption, do not replay the permit. Use a separately authorized recovery operation that verifies durable Ledger/filesystem state and records its own audit outcome.

The Core permit store and Work 28 upload Ledger must not be assumed to share an atomic transaction. Define the cross-store recovery protocol before runtime wiring; a consumed permit alone is not evidence of file publication.

## 4. Integration boundary

- Core must expose the capability only through an authenticated server-side route. The current separate port-8001 authority server is not proof that Core :8000 mounts this route.
- MCP 8030 must obtain trusted principal identity from its authenticated transport/session, then call Core. It must not accept principal, grant state, policy version, revocation epoch or authorization booleans from tool input.
- Upload handlers must revalidate authorization on every operation and bind the result to the same upload lock/ledger row used for the filesystem mutation.
- F04 tool registration must remain disabled until F03 route, transport principal, policy provider and revocation behavior are independently verified.

## 5. Required acceptance tests

1. Wrong/unenrolled principal; principal not allowed for Work; cross-Work grant use.
2. Wrong destination; wrong mapping ID/version; policy-version drift; stale revocation epoch.
3. Expired and revoked grant; revocation between BEGIN and CHUNK/FINALIZE/ABORT.
4. Oversized file; reserved-byte quota excess; active-upload concurrency excess.
5. Forged token; malformed token; token never appears in persisted rows, audit or error text.
6. FINALIZE permit bound to different upload/destination/bytes/SHA; expired permit; replayed permit.
7. Two concurrent consumers of the same permit: exactly one succeeds.
8. Crash/restart at permit issue, permit consume, publication and audit boundaries; recovery must not turn a consumed permit into a second publication authority.
9. Core route tests prove the principal is derived from the authenticated header/session, not request JSON.
10. MCP 8030 integration tests prove no tool argument can override principal, Work, grant or policy fields.

## 6. Decision and status

This document is a source-traced design, not an implementation or approval to activate runtime services.

- F03: **BLOCKED** — dedicated capability and transactional permit are not implemented or mounted in Core :8000.
- F04: **BLOCKED** — MCP 8030 upload tools remain unregistered/unwired.
- Execution Gate: **CLOSED**.
- Release: **NOT RELEASED**.
- PR #108: Draft/review-only; do not merge as a complete upload implementation.
