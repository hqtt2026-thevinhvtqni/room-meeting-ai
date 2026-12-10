# WP-CO-05 R-04 — Canonical Lease Binding & Commit-Result Reconciliation Design (B2b.5P)

Date: 2026-12-10  
Status: PURE REFERENCE CONTRACT IMPLEMENTED / CI #312–#314 SUCCESS / NO PERSISTENCE OR DISPATCH  
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`  
Predecessor: B2b.5O IPC / Durable Lease Journal Cross-Component Reconciliation Audit

## 1. Decision

B2b.5P defines a deterministic, non-authoritative reference for:
1. Canonical fingerprinting of the durable lease identity tuple.
2. Classifying whether a request was committed when a Broker response was lost.

The module does not read SQLite, authenticate a fingerprint, persist request receipts, inspect Windows state, authorize execution, dispatch a worker, or retry an operation.

## 2. Canonical durable binding

The immutable durable tuple is:
- machine enrollment ID;
- lease ID and lease generation;
- Grant ID and Execution ID;
- policy epoch;
- snapshot ID;
- Workspace root ID;
- stable Job identity.

The reference serializes exactly these fields as UTF-8 JSON with sorted keys, compact separators and no insignificant whitespace, then computes lowercase SHA-256 with the `sha256:` prefix.

Per-channel/per-process values are intentionally excluded from the durable fingerprint:
- channel nonce;
- Broker process identity;
- W14 process identity.

Those values must be authenticated at the native IPC boundary. A new channel nonce or process identity must not silently rewrite the durable lease identity.

The fingerprint is an unkeyed consistency digest only. It is not a signature, authentication, trusted machine enrollment, Core Grant proof or anti-rollback anchor.

## 3. Request intent and committed receipt

The pure contract models a request intent with:
- lease ID and generation;
- request sequence;
- request ID and nonce;
- operation;
- durable binding fingerprint;
- canonical request digest.

A committed receipt adds:
- resulting lease state;
- durable event hash.

A future Broker adapter must persist these values in the same transaction as the corresponding durable lease event. The current SQLite journal does not yet implement this receipt schema or lookup API.

## 4. Reconciliation outcomes

| Outcome | Conditions | Safety meaning |
|---|---|---|
| COMMITTED_MATCH | Exactly one valid record exists at the same lease/generation/sequence and request ID, nonce, operation, binding fingerprint and request digest all match; verified head includes that sequence | Return the prior recorded result. Never dispatch the worker again. If the current head is UNKNOWN/RELEASED, the historical match does not make the lease resumable. |
| SEQUENCE_CONFLICT | Same sequence contains a different request, or request ID/nonce is reused at another sequence in the same generation | Reject; do not dispatch. |
| NOT_COMMITTED | No matching/conflicting receipt; chain is verified; generation matches; head is in a resumable state; durable head sequence is exactly one before the intent | Classification only. A separate authority path must still revalidate Grant, policy, machine and Workspace before any dispatch. |
| UNKNOWN | Chain unverified; malformed/duplicate receipt; generation mismatch; head invalid/nonresumable; head advanced without matching receipt; or sequence gap | Fail closed; no auto-redispatch and no release inference. |

The classifier rejects invalid head states and exact records that appear ahead of the verified head. It never performs an action.

## 5. Crash/retry invariant

A lost response after commit must not cause a second worker dispatch:
1. Reopen the durable journal under authenticated Broker identity.
2. Verify the complete event chain and materialized head.
3. Query the exact lease/generation/sequence receipt.
4. Compare request ID, nonce, operation, binding fingerprint and request digest.
5. Return the prior result only on an exact match.
6. If no receipt exists, classify NOT_COMMITTED only when the verified head is exactly one sequence behind and the lease remains in a resumable state.
7. Any other outcome is UNKNOWN/CONFLICT and remains blocked.

No exactly-once external side effect is claimed by this reference model. It only specifies how a future adapter must avoid redispatch after a known commit.

## 6. Tests

The pure tests cover:
- canonical fingerprint stability;
- each durable binding field changing the fingerprint;
- bool/float rejection for epoch/generation;
- exact committed request match;
- same-sequence request mismatch;
- request ID/nonce reuse at another sequence;
- verified head one sequence behind;
- head advanced without receipt;
- unverified chain, generation mismatch and nonresumable state;
- duplicate or malformed receipt;
- invalid durable head state and malformed head arguments.

## 7. Explicit non-goals

Not implemented:
- SQLite schema migration, event receipt persistence or query API;
- durable request ID/nonce uniqueness constraints;
- actual canonical fingerprint generation inside `SQLiteLeaseJournal`;
- signed or MACed receipts, signer, key or trusted machine enrollment;
- native IPC, process/token authentication, channel binding or trusted time;
- W14/W10 adapter, worker dispatch, exactly-once external side effect or native recovery;
- Windows 10 build 19045 LocalSystem acceptance.

All inputs, including `head_chain_verified` and committed records, are caller-supplied test fixtures in this model. Their values are not trusted evidence.

## 8. Verification and gate status

- CI #312 (`48490223107`): SUCCESS; Ubuntu 296 passed / 10 skipped; Windows 297 passed / 9 skipped.
- CI #313 (`48490291124`): SUCCESS; Ubuntu 296 passed / 10 skipped; Windows 297 passed / 9 skipped.
- CI #314 (`48490306591`): SUCCESS; Ubuntu 297 passed / 10 skipped; Windows 298 passed / 9 skipped.
- CI #311 failed during collection because a parameterization decorator was attached to the wrong test; corrected in the following test commit and #312 passed.

- B2b.5P pure binding/reconciliation model: IMPLEMENTED / CI-VERIFIED.
- Durable SQLite integration: NOT IMPLEMENTED.
- Persistent replay/commit receipt: NOT IMPLEMENTED.
- Native Broker IPC and worker dispatch: NOT IMPLEMENTED.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Privileged runner: INERT / EXIT 90.
- W14 R-04 HTTP gate: CLOSED / HTTP 503.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

No PC, service, account, privilege, ACL, registry, deployment, merge or gate change was made.
