# WP-CO-05 / R-04 — B2b.5P Canonical Binding & Commit Reconciliation Addendum

- Owner: Xu coordination
- Workstream: WP-CO-05, R-04, Task 4 — Durable Lease Binding / Retry Safety
- Date-Time: 2026-12-10
- Status: PURE SOURCE + TESTS IMPLEMENTED; CI #312–#314 SUCCESS; NO PERSISTENCE OR DISPATCH

## Finding

B2b.5O identified two missing cross-component contracts:
1. The journal stores an opaque binding fingerprint but does not define its canonical durable tuple.
2. IPC tracks request IDs/nonces only in memory; the journal has no durable receipt lookup to classify a request whose commit succeeded but response was lost.

## Implementation

Added `execution_host/r04_lease_binding_reconciliation.py`:
- `DurableLeaseBinding`: exact durable tuple of machine enrollment, lease ID/generation, Grant, Execution, policy epoch, snapshot, Workspace root and Job identity.
- Canonical UTF-8 JSON serialization with sorted keys, compact separators and deterministic SHA-256 fingerprint.
- Channel nonce and Broker/W14 process identities are excluded from the durable fingerprint as per-channel/process bindings.
- `RequestIntent` and `CommittedRequest` pure data contracts.
- `reconcile_committed_request()` outcomes: COMMITTED_MATCH, SEQUENCE_CONFLICT, NOT_COMMITTED and UNKNOWN.
- Requires verified head before trusting any receipt; rejects duplicate/invalid records, mismatched request identity, invalid head state, generation mismatch and sequence gaps.
- Exact historical commit may be returned as COMMITTED_MATCH while current UNKNOWN/RELEASED state remains nonresumable.
- NOT_COMMITTED is returned only when verified head is exactly one sequence behind, same generation, resumable state and no conflicting receipt.
- No database, IPC, worker dispatch, authorization, persistence or retry action exists.

## Regression coverage

Tests cover fingerprint stability and field sensitivity; bool/float rejection; exact committed match; request mismatch; request ID/nonce reuse; safe not-committed classification; head advanced without receipt; unverified head; generation mismatch; UNKNOWN/RELEASED; duplicate/invalid receipt; malformed head state and argument types.

## Commits

- Reference source: `2fc7f02e23f4e03f0921fc7430629e2f2652d39d`
- Initial tests: `68d1f2e8348e83f3096a9c3185492949b0a2a148`
- Workflow: `3846ad985c68d6c5f181963fb7077ff308d6eb01`
- Verified-head-before-match fix: `eb47c076a44bec8fcd7ae4829c031121afa1ca68`
- Head-state allowlist fix: `165a118d8d82e6c0ea97395730a21beca0dab3a4`
- Tests for verified head and historical match: `551636909bce17c67e120031ab890054bef2ec5c`
- Parametrization correction: `e071d88f8060c78023c15316401ca0db3d6b2f26`
- Invalid head-state regression: `aa7d319d71094b76c3c37bb0492565fa7323d8cb`
- Design: `f9a0f3d1e2ba24812850710f861efab069aab1e6`

## CI evidence

- CI #307 / `48489997574`: SUCCESS.
- CI #308 / `48490039285`: SUCCESS.
- CI #309 / `48490055414`: SUCCESS.
- CI #310 / `48490119134`: SUCCESS; source tests passed.
- CI #311 / `48490139930`: FAILED during collection because a parameterization decorator was attached to the wrong test; correction committed in `e071d88f8060c78023c15316401ca0db3d6b2f26`.
- CI #312 / `48490223107`: SUCCESS; Ubuntu 296 passed / 10 skipped; Windows 297 passed / 9 skipped.
- CI #313 / `48490291124`: SUCCESS; Ubuntu 296 passed / 10 skipped; Windows 297 passed / 9 skipped.
- CI #314 / `48490306591`: SUCCESS; Ubuntu 297 passed / 10 skipped; Windows 298 passed / 9 skipped.

## Limits

The canonical digest is unkeyed and not authentication. `head_chain_verified` and receipt records are caller-supplied in tests. SQLite event receipt persistence, durable request ID/nonce uniqueness, journal integration, native IPC, authenticated peer identity, W14/W10 integration and Windows 10 build 19045 acceptance remain NOT IMPLEMENTED/NOT RUN.

No PC, service, account, privilege, ACL, registry, deployment, merge or gate change was made.
