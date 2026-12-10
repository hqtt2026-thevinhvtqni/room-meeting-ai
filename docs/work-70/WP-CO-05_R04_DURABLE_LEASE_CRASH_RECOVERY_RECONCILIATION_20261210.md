# WP-CO-05 R-04 — Durable Lease Journal & Crash-Recovery Reconciliation (B2b.5N Task 4)

Date: 2026-12-10  
Status: REFERENCE IMPLEMENTATION + STRICT INPUT VALIDATION UPDATED / HOSTED CI PENDING / NATIVE RECOVERY NOT RUN  
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`  
Scope: crash recovery and durable lease reconciliation only.

## 1. Decision and safety invariant

A process restart is a loss of volatile authority context, not proof that the operating-system execution has stopped. Every nonterminal lease found during recovery is fenced to `UNKNOWN`. Recovery never changes a lease to `RELEASED`, never reuses a stale numeric HANDLE, and never authorizes a worker to resume.

The journal is a durable record of intent and observed protocol transitions. It is not the source of truth for current process, token, Job Object, HANDLE, or evidence-writer state. Those facts must be freshly obtained from trusted native Broker/OS adapters before a separate, reviewed reconciliation decision.

## 2. Implementation

- `execution_host/r04_durable_lease_journal.py`
- `tests/test_w14_r04_durable_lease_journal.py`
- Existing `.github/workflows/w14-r04-http-gate.yml` includes the journal test module.

The reference journal uses SQLite WAL, requests `synchronous=FULL`, enables foreign keys and a bounded busy timeout, and uses `BEGIN IMMEDIATE` transactions for lease-head/event updates. Each event is append-only at the application layer and includes a SHA-256 hash chained to the prior event. The materialized lease head stores the current state, sequence, generation and last event hash.

The update path uses expected-sequence compare-and-swap. A stale writer fails closed. An invalid transition rolls back without advancing the event chain.

### Strict numeric input validation

The journal now requires exact Python `int` values (not subclasses) and positive values for:
- `policy_epoch` passed to `create()`;
- `expected_sequence` passed to `transition()`.

This deliberately rejects `True` and `False`, because Python's `bool` is a subclass of `int`. It also rejects floats, numeric strings, zero and negative values before opening a write transaction. Regression tests assert that invalid inputs create no lease/event and do not advance an existing lease.

### Materialized-head integrity cross-check

The event chain now validates its genesis record against the materialized immutable binding fields (`grant_id`, `execution_id`, `policy_epoch`) and validates the final event state/generation against the materialized head. Event state continuity and generation progression are checked across the chain. Recovery validates every stored head, including rows already marked `UNKNOWN` or `RELEASED`, before selecting nonterminal candidates to fence. This prevents a corrupted head from being silently skipped merely because its state field was changed to a terminal/fenced label.

These checks detect divergence between the event history and materialized view. They do not authenticate a database against an attacker able to rewrite both records and recompute the unkeyed hashes.

## 3. Recovery algorithm

1. Open the journal and require WAL mode.
2. Start one `BEGIN IMMEDIATE` transaction to serialize recovery against concurrent journal writers.
3. Enumerate all lease heads not already terminal (`RELEASED`) or fenced (`UNKNOWN`).
4. Validate the complete event chain for every candidate, including genesis linkage, event hashes, previous-hash linkage, contiguous sequence, materialized head sequence and head hash.
5. If any candidate chain is invalid, abort and roll back the entire recovery transaction; do not fence only a subset and do not repair or truncate.
6. Only after every candidate validates, append a `RECOVERY_FENCE` event for each candidate, increment sequence and generation, and set state to `UNKNOWN` atomically.
7. A repeated recovery pass is idempotent for already-`UNKNOWN` leases.
8. Independently inspect OS state using newly opened, authenticated handles and fresh process identity. Missing, conflicting or incomplete evidence leaves the lease UNKNOWN.
9. Do not resume or release through this journal. Any future reconciliation outcome requires a separately specified and reviewed native authority path.

## 4. Crash and failure matrix

| Failure point | Durable outcome | Recovery rule |
|---|---|---|
| Before transaction commit | SQLite rolls back incomplete transaction | Read last committed event; fence nonterminal lease after full-chain validation |
| After commit, before response | Event and head are committed together | Retry observes advanced sequence; no duplicate transition |
| Broker crash with active Job Object | Lease becomes UNKNOWN | Reopen Job by verified durable identity; query/terminate under native policy |
| Broker crash after Job termination | Lease remains UNKNOWN | Freshly verify termination; do not infer from stale journal |
| W14 disconnect or PID disappears | Lease becomes UNKNOWN | PID absence alone is insufficient |
| Database busy/corrupt/unavailable | No positive recovery conclusion | Fail closed; block new authority and preserve evidence |
| Event hash mismatch | Integrity verification fails | Quarantine journal; no automatic repair or release |
| One corrupt candidate among several | Entire recovery transaction rolls back | No candidate receives a recovery fence |
| Repeated recovery | No second fence event for UNKNOWN lease | Idempotent; require a new recovery epoch for a later boot |

## 5. Deliberate limitations

- This is a reference persistence primitive, not production Broker integration.
- It does not store or authenticate OS HANDLE values, process tokens, Job Object handles, or pipe identities.
- It does not implement a release proof verifier or any transition from UNKNOWN to RELEASED.
- Hash chaining detects accidental or unsophisticated database alteration; it is not an authenticity guarantee against an attacker able to rewrite the database and recompute hashes. A protected external anchor/signature is not yet designed.
- SQLite WAL/FULL does not by itself prove hardware power-loss durability, directory ACL correctness, backup/restore safety, anti-rollback, or single-writer deployment.
- The concurrent-writer regression uses two independent journal instances/SQLite connections in one process. It is not multi-process or multi-host acceptance.
- No LocalSystem Win10 19045 native crash-injection, abrupt power-loss, disk-full, WAL recovery, database corruption, multi-process stress, or Job Object reconciliation test has run.
- No W14/W10 runtime integration, service, Named Pipe, privilege, account, ACL, or process changes are included.

## 6. Acceptance tests and CI evidence

The tests cover:
1. Create and verify the event hash chain.
2. Restart fencing of active leases to UNKNOWN.
3. Idempotent repeat recovery and no RELEASED transition through the journal.
4. Stale sequence compare-and-swap rejection.
5. Invalid transition rollback without event advancement.
6. Event tamper detection and head-sequence mismatch.
7. Atomic fail-closed recovery when any candidate chain is corrupt.
8. Missing lease remains missing; no reconstruction by guess.
9. Connection closure when a read raises.
10. Two independent journal instances contend on one sequence; exactly one writer commits.
11. Strict rejection of bool, float, string, zero and negative `policy_epoch` and `expected_sequence`.

CI #269 (`48482394892`) completed SUCCESS on head `bb71b7ec534ef9b74d8a37c8d6062c249ecc1007`, covering the concurrent-writer test before strict numeric validation.

After F-03 remediation, CI #271 (`48487646550`) and #272 (`48487700911`) completed SUCCESS on both Windows-latest and Ubuntu-latest. Strict numeric validation tests are therefore CI-verified.

The materialized-head integrity change had three intermediate failed runs (#276–#278) because a source-edit formatting error introduced a literal escaped newline in the Python file. The issue was corrected before run #279. CI #279 (`48488077465`) then completed SUCCESS: Ubuntu 229 passed / 10 skipped; Windows 230 passed / 9 skipped. CI #280 (`48488179736`) completed SUCCESS after recovery was changed to validate all heads: Ubuntu 229 passed / 10 skipped; Windows 230 passed / 9 skipped. CI #281 (`48488201840`) completed SUCCESS with the additional recovery regression: Ubuntu 230 passed / 10 skipped; Windows 231 passed / 9 skipped.

The successful hosted jobs execute the configured Python test suite and Windows PowerShell guard checks; they are not native Win10 build 19045 LocalSystem acceptance.

Hosted CI establishes only Python/SQLite reference behavior. It does not establish Windows native recovery.

## 7. Gate status

- Durable journal reference: IMPLEMENTED.
- Corrupt-chain write/recovery fail-closed checks: IMPLEMENTED.
- Concurrent independent-connection regression: CI SUCCESS at pre-F-03 head.
- Strict numeric input validation: SOURCE/TEST VERIFIED; CI #271 and #272 SUCCESS.
- Materialized-head/genesis binding integrity and all-head recovery validation: SOURCE/TEST VERIFIED; CI #279, #280 and #281 SUCCESS on Windows-latest and Ubuntu-latest.
- Broker/OS reconciliation: NOT IMPLEMENTED.
- Native Win10 19045 LocalSystem crash recovery: NOT RUN.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- W14 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

No merge, deployment, service start, Named Pipe creation, account/privilege/ACL change, or W14 gate change is authorized or performed.
