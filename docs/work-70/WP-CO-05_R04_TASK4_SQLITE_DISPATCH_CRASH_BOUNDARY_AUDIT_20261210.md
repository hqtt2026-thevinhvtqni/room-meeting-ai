# R-04 Task 4 — SQLite Receipt / Dispatch Crash-Boundary Audit

**Work:** W70 / WP-CO05 / R-04 Windows Workspace Broker  
**Role:** Vi — CODER / BUILD OWNER  
**Date:** 2026-12-10  
**Status:** SOURCE TRACE COMPLETE FOR THE BOUNDED FILE SET; DESIGN GAP OPEN  
**Scope:** Read-only source audit; no native execution, provisioning, service changes, merge, deployment, or gate transition.

## 1. Source set and exact revision

Inspected on branch `work/wp-co05-r04-windows-broker-20261209`:

- `execution_host/r04_broker_ipc_contract.py` — blob `2af0bb388fefa7a92f870245c2d838c7f5b0eba5`
- `execution_host/r04_broker_journal_adapter.py` — blob `6c3950e21996e8c436add74da9c85fa5f5c06509`
- `execution_host/r04_durable_lease_journal.py` — blob `0dd08cad991f682f39ea5fcd305f600af5395196`
- `execution_host/r04_lease_binding_reconciliation.py` — blob `340b4dc9c4214fcfb3709106ebe186b1488b311c`

This is a bounded source review, not proof that no other dispatch integration exists elsewhere in the repository.

## 2. What is transactionally guaranteed

### 2.1 ACQUIRE receipt

`SQLiteLeaseJournal.create_request()` uses one SQLite `BEGIN IMMEDIATE` transaction to:
1. insert the lease head;
2. append the `ACQUIRE_COMMITTED` event including the request receipt payload;
3. insert the matching `request_receipts` row;
4. update the head event hash; and
5. commit.

Any exception rolls the transaction back. This establishes atomicity among the lease head, event-chain event, and request-receipt row within the SQLite database.

### 2.2 Subsequent lifecycle request receipt

`SQLiteLeaseJournal.commit_request()` similarly performs, in one SQLite transaction:
1. head sequence and generation checks;
2. full event-chain / receipt consistency validation;
3. binding fingerprint comparison with the genesis event;
4. allowed lifecycle transition validation;
5. append of lifecycle event containing `_request_receipt`;
6. insertion of the matching `request_receipts` row;
7. compare-and-swap update of lease head; and
8. commit.

The unique/constraint conflict path rolls back and reports a replay conflict. This is durable request-intent/lifecycle bookkeeping, not an atomic transaction with a Windows side effect.

## 3. What the receipt does NOT prove

The adapter's `commit_validated_ipc_request()` derives a binding fingerprint and canonical request digest, then calls the SQLite journal. Its own module contract says it is not an IPC server and does not authenticate Windows peers. Its implementation does not dispatch a worker or invoke a native operation.

The journal's `commit_request()` docstring explicitly describes a persistence primitive and says it does not authenticate, authorize, or dispatch a worker. The receipt records request identity, operation, binding fingerprint, digest, resulting lease state and event hash. It is not a worker-start receipt, side-effect-start receipt, operation outcome, evidence-finalization receipt, or lease-release proof.

Therefore, **COMMITTED_MATCH means the request receipt was committed**, not that the requested OS operation ran or completed.

## 4. Restart and lost-response behavior

`recover_after_restart()` verifies all lease event chains and atomically appends a `RECOVERY_FENCE` for every nonterminal lease, moving it to `UNKNOWN` and incrementing generation. It does not infer that a worker stopped, that a side effect did not occur, or that release is safe.

`reconcile_request()` is read-only. The reconciliation helper can classify an exact committed request as `COMMITTED_MATCH`, but it marks a lease in `UNKNOWN` or `RELEASED` as non-resumable. A missing matching receipt can yield `NOT_COMMITTED` only when the verified head is immediately before the request sequence in the same generation and is in a resumable state. It never authorizes redispatch.

This is fail-closed and prevents a blind retry, but it intentionally leaves the side-effect outcome unresolved.

## 5. Crash-boundary analysis

| Crash point | Durable facts available | Safe conclusion |
|---|---|---|
| Before SQLite transaction commit | No committed receipt if rollback is confirmed | Request receipt absent; do not infer side-effect status unless dispatch is structurally impossible before commit |
| After receipt commit, before worker dispatch | Request receipt committed | Side effect may not have started; current receipt alone cannot prove this |
| After worker dispatch, before worker-start evidence | Request receipt committed | Worker/side effect may have started; outcome UNKNOWN |
| During native side effect | Request receipt committed | Outcome UNKNOWN unless operation-specific native reconciliation exists |
| After side effect, before result/evidence persistence | Request receipt committed | Side effect may have completed; outcome UNKNOWN |
| After evidence finalization, before durable finalization receipt | Evidence may exist but is not transactionally coupled to journal | Must independently verify evidence provenance and finalization state |
| After durable finalization, before lease release | Finalization may be durable; release predicates still need proof | Do not infer release from finalization alone |

**Critical gap:** SQLite's local transaction cannot atomically include process creation, Windows API side effects, external filesystem effects, evidence finalization, or lease release. No inspected function couples the request receipt to an outbox/worker-stage state machine or to an operation-specific idempotency/reconciliation key.

## 6. Required architecture before claiming exactly-once or safe resume

1. Keep the current request receipt as the durable acceptance/idempotency record; do not relabel it as an outcome receipt.
2. Add a transactionally coupled dispatch-outbox row keyed by the full immutable request identity: lease ID, generation, sequence, request ID, nonce, operation, binding fingerprint and canonical request digest.
3. Use explicit worker stages with append-only transitions, e.g. `PENDING_DISPATCH`, `DISPATCH_CLAIMED`, `WORKER_BOUND`, `SIDE_EFFECT_STARTED`, `SIDE_EFFECT_CONFIRMED`, `EVIDENCE_FINALIZED`, `RELEASE_ELIGIBLE`, `RELEASED`, plus `UNKNOWN` / `CONFLICT`. These are proposed states, not current implementation.
4. Give every side-effecting operation a stable operation key and define operation-specific recovery. A dispatcher retry must query/reconcile that key; it must not simply call the native operation again.
5. Make worker ownership and process identity binding part of the dispatch claim, using retained OS handles and independently verified token/process evidence. Caller-supplied PID or booleans are insufficient.
6. Separate request receipt, worker-stage receipt, operation outcome, evidence-finalization manifest and lease-release receipt. Each must have distinct semantics and verifier rules.
7. On restart, fence first. A reconciler may advance from `UNKNOWN` only when independent native and durable evidence proves the exact operation state; otherwise remain blocked for manual/authorized resolution.
8. Define crash-injection tests at every boundary in §5, including process termination between each database commit and OS side effect, duplicate dispatch, PID reuse, stale generation, journal corruption, evidence tampering and failed cleanup.

A transactional outbox closes the database-to-dispatch scheduling gap, but **does not by itself provide exactly-once OS effects**. Exactly-once claims require idempotent native operations or independently queryable operation keys and recovery semantics.

## 7. Decision and gate impact

- SQLite request receipt + event/head atomicity: **SOURCE-VERIFIED** in the inspected journal implementation.
- Full receipt reconciliation: **SOURCE-VERIFIED** in the inspected adapter/journal/reconciliation path.
- Atomic coupling to worker dispatch or native side effect: **NOT DEMONSTRATED**.
- Worker completion / operation outcome receipt: **NOT DEMONSTRATED** in this bounded source set.
- Evidence finalization / lease release atomic coupling: **NOT DEMONSTRATED** in this bounded source set.
- Safe redispatch after crash: **NOT AUTHORIZED** by current reconciliation path.
- Exactly-once side effect: **NOT ESTABLISHED**.

No source behavior was changed in this audit. Layer A remains IN PROGRESS; Layer B remains BLOCKED; Layer C NOT RUN; Trust Anchor NOT SELECTED; W14 HTTP 503 CLOSED; G1 CLOSED; PR remains OPEN / DRAFT / UNMERGED. Xu review is required for the proposed state machine and recovery authority before implementation crosses into native/privileged integration.

**[KÝ: VI | CODER / BUILD OWNER]**
