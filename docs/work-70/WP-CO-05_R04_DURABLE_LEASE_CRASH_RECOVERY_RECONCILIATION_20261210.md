# WP-CO-05 R-04 — Durable Lease Journal & Crash-Recovery Reconciliation (B2b.5N Task 4)

Date: 2026-12-10  
Status: REFERENCE IMPLEMENTATION + TESTS ADDED / HOSTED CI PENDING / NATIVE RECOVERY NOT RUN  
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`  
Scope: crash recovery and durable lease reconciliation only.

## 1. Decision and safety invariant

A process restart is a loss of volatile authority context, not proof that the operating-system execution has stopped. Every nonterminal lease found during recovery is fenced to `UNKNOWN`. Recovery never changes a lease to `RELEASED`, never reuses a stale numeric HANDLE, and never authorizes a worker to resume.

The journal is a durable record of intent and observed protocol transitions. It is not the source of truth for current process, token, Job Object, HANDLE, or evidence-writer state. Those facts must be freshly obtained from trusted native Broker/OS adapters before a separate, reviewed reconciliation decision.

## 2. Added implementation

- `execution_host/r04_durable_lease_journal.py`
- `tests/test_w14_r04_durable_lease_journal.py`
- Existing `.github/workflows/w14-r04-http-gate.yml` now includes the new test module.

The reference journal uses SQLite WAL, requests `synchronous=FULL`, enables foreign keys and a bounded busy timeout, and uses `BEGIN IMMEDIATE` transactions for lease-head/event updates. Each event is append-only at the application layer and includes a SHA-256 hash chained to the prior event. The materialized lease head stores the current state, sequence, generation and last event hash.

The update path uses expected-sequence compare-and-swap. A stale writer fails closed. An invalid transition rolls back without advancing the event chain.

## 3. Recovery algorithm

1. Open the journal and require WAL mode.
2. Start one `BEGIN IMMEDIATE` transaction to serialize recovery against concurrent journal writers.
3. Enumerate all lease heads not already terminal (`RELEASED`) or fenced (`UNKNOWN`).
4. For each lease, append a `RECOVERY_FENCE` event containing a recovery identifier and reason.
5. Increment both sequence and generation and set state to `UNKNOWN` atomically with the event insert.
6. Commit the transaction. A repeated recovery pass is idempotent for already-UNKNOWN leases.
7. Independently inspect OS state using newly opened, authenticated handles and fresh process identity. Missing, conflicting or incomplete evidence leaves the lease UNKNOWN.
8. Do not resume or release through this journal. Any future reconciliation outcome requires a separately specified and reviewed native authority path.

## 4. Crash and failure matrix

| Failure point | Durable outcome | Recovery rule |
|---|---|---|
| Before transaction commit | SQLite rolls back incomplete transaction | Read last committed event; fence nonterminal lease |
| After commit, before response | Event and head are committed together | Retry observes advanced sequence; no duplicate transition |
| Broker crash with active Job Object | Lease becomes UNKNOWN | Reopen Job by verified durable identity; query/terminate under native policy |
| Broker crash after Job termination | Lease remains UNKNOWN | Freshly verify termination; do not infer from stale journal |
| W14 disconnect or PID disappears | Lease becomes UNKNOWN | PID absence alone is insufficient |
| Database busy/corrupt/unavailable | No positive recovery conclusion | Fail closed; block new authority and preserve evidence |
| Event hash mismatch | Integrity verification fails | Quarantine journal; no automatic repair or release |
| Repeated recovery | No second fence event for UNKNOWN lease | Idempotent; require a new recovery ID only for a later boot/recovery epoch |

## 5. Deliberate limitations

- This is a reference persistence primitive, not production Broker integration.
- It does not store or authenticate OS HANDLE values, process tokens, Job Object handles, or pipe identities.
- It does not implement a release proof verifier or any transition from UNKNOWN to RELEASED.
- Hash chaining detects accidental or unsophisticated database alteration; it is not an authenticity guarantee against an attacker able to rewrite the database and recompute hashes. A protected external anchor/signature is not yet designed.
- SQLite WAL/FULL does not by itself prove hardware power-loss durability, directory ACL correctness, backup/restore safety, anti-rollback, or single-writer deployment.
- No LocalSystem Win10 19045 native crash-injection, abrupt power-loss, disk-full, WAL recovery, database corruption, concurrent-process stress, or Job Object reconciliation test has run.
- No W14/W10 runtime integration, service, Named Pipe, privilege, account, ACL, or process changes are included.

## 6. Acceptance tests added

The new tests cover:
1. Create and verify the event hash chain.
2. Restart fencing of active leases to UNKNOWN.
3. Idempotent repeat recovery.
4. No RELEASED transition through the recovery journal.
5. Stale sequence compare-and-swap rejection.
6. Invalid transition rollback without event advancement.
7. Event tamper detection.
8. Missing lease remains missing; no reconstruction by guess.

Hosted CI has been wired but is pending readback. Passing hosted tests will establish only Python/SQLite reference behavior, not Windows native recovery.

## 7. Gate status

- B2b.5M protocol contract: prior source stage complete; native IPC/authentication not implemented.
- Task 4 durable journal reference: source and tests added; hosted CI pending.
- Broker/OS reconciliation: NOT IMPLEMENTED.
- Native Win10 19045 LocalSystem crash recovery: NOT RUN.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- W14 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

No merge, deployment, service start, Named Pipe creation, account/privilege/ACL change, or W14 gate change is authorized or performed.
