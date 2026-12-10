# WP-CO-05 R-04 — Persistent Request Receipt / Atomic Journal Integration (B2b.5Q)

Date: 2026-12-10
Status: SOURCE IMPLEMENTED / REGRESSION ADDED / CI NOT YET VERIFIED
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`
Predecessor: B2b.5P pure canonical binding and commit-result reconciliation

## 1. Scope

B2b.5Q moves request receipts from a pure in-memory reference shape into the SQLite durable lease journal. It does not implement Broker IPC, authorization, peer authentication, worker dispatch, or external side-effect exactly-once semantics.

## 2. Schema

New table `request_receipts` stores:
- lease_id, generation, sequence;
- request_id, nonce, operation;
- binding_fingerprint, request_digest;
- result_state, event_hash.

Constraints:
- primary key: (lease_id, generation, sequence);
- unique: (lease_id, generation, request_id);
- unique: (lease_id, generation, nonce);
- foreign key: (lease_id, sequence) to the durable lease event.

The event's canonical payload duplicates the receipt fields under `_request_receipt`. The receipt row and event are cross-checked during full-chain verification. Receipt operation must map to the exact lifecycle event type.

## 3. Atomic write contract

`SQLiteLeaseJournal.commit_request()`:
1. validates exact positive integer sequence/generation and SHA-256-shaped binding/request digests;
2. opens `BEGIN IMMEDIATE`;
3. reads the current materialized head and requires expected sequence + generation;
4. validates the entire event chain and all existing receipt rows;
5. requires the supplied binding fingerprint to equal the genesis binding;
6. validates the operation-to-event/state transition allowlist;
7. appends the event containing the receipt payload;
8. inserts the receipt row;
9. compare-and-swaps the materialized head;
10. commits once.

Any uniqueness/foreign-key/integrity failure rolls back event, receipt and head together. The operation allowlist deliberately excludes RELEASE and RECOVER. No caller can use this API to release an UNKNOWN lease.

## 4. Verified read contract

`get_request_receipts(lease_id, generation=...)` returns rows only after verifying:
- the full event chain and materialized head;
- receipt/event sequence, generation and event hash;
- exact receipt field equality;
- operation/event-type mapping;
- request ID and nonce shape;
- canonical SHA-256 string shape;
- no orphan event receipt or orphan receipt row.

A missing or corrupted receipt row makes the chain unverifiable. The API returns persisted records only; it does not dispatch or retry.

## 5. Regression coverage added

- receipt persists across journal reopen;
- receipt fields and event hash match the committed event;
- duplicate request ID and duplicate nonce each fail and roll back;
- binding fingerprint mismatch leaves the journal unchanged;
- receipt row tampering invalidates chain verification;
- malformed digest and bool generation reject before writes;
- changing receipt operation while recomputing unkeyed event hash still fails because operation must match event type.

## 6. Evidence

- Source implementation: `c352a1342434a1a94217a7024fd9d0868abb13be`
- Test implementation: `a04ab205aa80abfa2a9b8cf2e778246d22dbea25`
- Operation/event semantic binding: `ad5d1ee203d8d46e5248f4191f0d2def2719c65e`
- Operation mismatch regression: `06939c7e0e03d2344439220b06ebd9b65ab91d98`

## 7. Important limitations

- CI for the new source/test head has not been read back. No PASS-CI is claimed.
- The SHA-256 values are caller-supplied, unkeyed consistency values. The journal does not authenticate the caller or prove that the request digest was derived from the actual wire request.
- The canonical binding fingerprint is compared with genesis, but the journal does not independently verify machine enrollment, Core Grant, policy, snapshot, Workspace root or Job identity.
- This SQLite reference is not a multi-host consensus or anti-rollback store.
- A COMMITTED receipt proves only that the local journal transaction committed. It does not prove that an external worker side effect occurred exactly once.
- No worker dispatch, retry, automatic resume, RELEASE, native IPC, Windows token/Job Object evidence, or native LocalSystem acceptance is added.

## 8. Gates and non-actions

- B2b.5Q source: IMPLEMENTED; CI: PENDING.
- B2b.5P pure reconciliation: CI-VERIFIED on earlier commits; integration with this persistence API still needs adapter-level tests.
- Layer A: IN PROGRESS.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Trust Anchor: NOT SELECTED.
- Privileged runner: INERT / EXIT 90.
- W14 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

No PC, service, account, privilege, ACL, registry, TPM, key, root, deployment, merge or production configuration changed.

## 9. Receipt bypass closure

A follow-up review found that the legacy generic `transition()` API could still append receipt-required lifecycle event types without a persistent receipt. This would make receipt enforcement optional if an adapter called the generic API.

Correction:
- `transition()` now rejects request lifecycle event types with `request_receipt_required` after verifying the current chain.
- Request lifecycle events must use `commit_request()` so the event and receipt are committed atomically.
- Existing lifecycle regression cases were migrated to the receipt API; a dedicated test proves the generic transition path cannot bypass receipt persistence.
- Corrupt-chain tests still verify the chain first and fail closed before the receipt-required guard.

Commits:
- Guard: `c0246d95670c5516f4d2ea066a3af5c368924205`
- Migrated regression tests: `862f7517ed7a29b89fe313ac27b955b6f806d39e`
- Bypass regression: `a431f4d660cca2e9ebeb9597b17e7a056d95839a`

## 10. CI evidence boundary

CI #334 / run `48504951478` completed SUCCESS for the earlier receipt implementation head `88eaab17572380b61011b052547caf73e8931b5e`: Ubuntu `306 passed, 10 skipped`; Windows hosted `307 passed, 9 skipped`. This run predates the receipt-bypass guard and the migrated/bypass tests above. It is not CI verification of the latest source head.

Latest code/test head after bypass closure: `a431f4d660cca2e9ebeb9597b17e7a056d95839a`. CI for that exact head: PENDING.

## 11. ACQUIRE receipt closure

The initial `create()` path remains a legacy unreceipted bootstrap and intentionally reconciles to UNKNOWN if treated as an ACQUIRE request. Added `create_request()` as the request-bearing path: it creates the lease head, ACQUIRE_COMMITTED genesis event and ACQUIRE receipt in one `BEGIN IMMEDIATE` transaction. The genesis event includes the receipt payload; chain verification cross-checks it against the receipt row. ACQUIRE is now part of the operation-to-event mapping.

New regressions cover exact ACQUIRE lost-response reconciliation and historical receipt matching after restart fencing. The latter returns the prior result while keeping the lease UNKNOWN/nonresumable.

- Source: `55957c2e84078fded1eab2c1073758c6f82bb869`
- Tests: `edd51e0411520eb8bacda42d04987163b4b89c87`

Do not use legacy `create()` for a Broker ACQUIRE request. The Broker-facing adapter must use `create_request()`. Legacy create remains only as a reference/bootstrap fixture until callers are migrated.
