# VI BUILD JOURNAL — TASK 4 FULL RECEIPT IDENTITY BINDING

- Work: W70 / WP-CO05 / R-04 Windows Workspace Broker
- Date: 2026-12-10
- Role: VI — CODER / BUILD OWNER
- PR: #100
- Branch: `work/wp-co05-r04-windows-broker-20261209`

## 1. Cross-check against existing durable journal

Read the existing implementation rather than relying only on the design:
- `execution_host/r04_broker_journal_adapter.py`
- `execution_host/r04_durable_lease_journal.py`
- `execution_host/r04_lease_binding_reconciliation.py`
- `execution_host/r04_broker_ipc_contract.py`

The authoritative read-only reconciliation model compares the request's lease ID,
lease generation, sequence, request ID, nonce, operation, binding fingerprint and
request digest, and verifies the event chain/head. The earlier new synthetic helper
did not yet represent all of these fields. It was therefore weaker than the actual
journal reconciliation contract and could not demonstrate full request/receipt
identity binding.

## 2. Changes

- Added lease ID to `PipeChannelState`; request claims must match that lease ID.
- Added lease ID, operation and binding fingerprint to `PipeRequestClaim`.
- Added lease ID, sequence, operation and binding fingerprint to
  `DurableReceiptClaim`.
- Receipt reconciliation now requires exact match of lease ID, lease generation,
  sequence, operation, binding fingerprint, request ID, request nonce, canonical
  digest and policy epoch.
- Reconnect now rejects a change in lease ID in addition to lease generation and
  policy epoch drift.
- Added fail-closed checks for unsupported operation values, malformed binding
  fingerprints, lease mismatch and receipt mismatch.
- Added regression for an unhashable operation claim. Source now checks the type
  before allowlist membership to avoid raising TypeError on malformed caller data.
- Updated the lifecycle design to document the full receipt identity tuple.

The new code remains a synthetic model. It does not replace
`reconcile_validated_ipc_request()` or the verified SQLite journal. The actual
adapter and journal remain the source for real receipt reconciliation; the helper
does not read or authenticate their data.

## 3. CI evidence and corrections

- Source full-identity commit: `f4e0f30305178e28500f7e156a1fc6f17124ff19`.
- Initial test fixture update: `d68514cb8e3ddff948e00d2f5a63fb96406b3452` (failed due duplicate/missing constructor fields).
- Corrected receipt fixtures: `a55f8ab1256d203bdc9aaa3a37614cb2349aee82`.
- Lease identity reconnect guard: `ef146714d15dfeb17c493b718345cda9d4af5179`.
- Full identity regression tests: `a3a8cf9e13d0da597382af2962b726b78cbf25ff`.
- Unhashable-operation source guard: `04b950ab3b9db9f3b8c97d5b3f92531f616ce0c9`.
- Unhashable-operation regression: `41222c3717aae35cd5d33d827b47e55648b166cf`.
- Design: `c2efd28e4d620604f068a72a13acf840d593a91b`.

CI run `48548680444` on test commit
`41222c3717aae35cd5d33d827b47e55648b166cf` completed:
- Ubuntu: SUCCESS.
- Windows: SUCCESS.
- PowerShell parser: SUCCESS.
- Synthetic JUnit gate fixtures: SUCCESS.
- Privileged runner fail-closed assertion: SUCCESS.
- R-04 regression suite: SUCCESS.

Earlier failed test fixture commits remain visible in GitHub Actions; no failures were hidden or treated as success.

## 4. Remaining limits

- Synthetic request/receipt objects are caller-supplied claims, not authenticated journal reads.
- The real SQLite journal provides append-only events, WAL, synchronous=FULL,
  transaction boundaries and hash-chain verification; its filesystem ACL, backup,
  disk/controller guarantees and LocalService deployment remain external acceptance
  requirements.
- The durable request receipt is not worker/side-effect completion evidence.
- No atomic transaction spanning SQLite receipt and native side-effect dispatch has
  been implemented. A committed receipt must not be interpreted as worker outcome.
- UNKNOWN, IN_PROGRESS, NOT_FOUND and CONFLICT remain blocked; no blind redispatch.

## 5. Gate and non-actions

- Layer A: IN PROGRESS.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Trust Anchor: NOT SELECTED.
- W14 role/session and token relationship policy: awaiting Xu.
- Service SID type / privilege allowlist: UNRESOLVED.
- W14 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

No service/account provisioning, privilege/ACL/DACL/registry change, native provider,
privileged runner execution, native acceptance, merge, deployment or gate opening
was performed.

[KÝ: VI | CODER / BUILD OWNER]
