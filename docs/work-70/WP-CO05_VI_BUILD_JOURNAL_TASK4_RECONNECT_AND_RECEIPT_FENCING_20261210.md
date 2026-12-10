# VI BUILD JOURNAL — TASK 4 RECONNECT AND DURABLE RECEIPT FENCING

- Work: W70 / WP-CO05 / R-04 Windows Workspace Broker
- Date: 2026-12-10
- Role: VI — CODER / BUILD OWNER
- PR: #100
- Branch: `work/wp-co05-r04-windows-broker-20261209`

## 1. Audit findings

The previous lifecycle model checked stale generation and request replay within one
channel, but it did not provide a deterministic reconnect transition contract or
an explicit receipt reconciliation decision for requests that crossed a disconnect.

A further issue was found during tests: closing a channel erased its active nonce,
so the model could not compare a replacement channel's nonce against the retired
generation. Without retaining a tombstone, the claimed nonce-reuse check was not
actually enforceable.

## 2. Changes

### Reconnect fencing

- Added `PipeReconnectAssessment` and
  `assess_pipe_reconnect_claims(previous, replacement)`.
- Requires prior channel closed, replacement channel open, strictly newer positive
  connection generation, new pipe-instance identifier, new channel nonce, same
  lease generation and policy epoch, and a fresh replacement channel with sequence
  zero and empty request history.
- Added `retired_channel_nonce` to `PipeChannelState`.
- `close_pipe_channel()` now clears the active nonce but preserves the prior nonce
  as a tombstone. Repeated close remains idempotent.
- Active-channel request and peer-binding checks reject a retired nonce on an open
  channel. Reconnect rejects reuse of the retired nonce.

The model compares only the immediately previous generation's tombstone; a native
Broker must preserve a durable or bounded generation history sufficient to prevent
nonce reuse across the required replay window. The synthetic function does not
mint generations or cryptographic nonces.

### Durable receipt reconciliation

- Added `DurableReceiptStatus`, `DurableReceiptClaim`,
  `DurableReceiptAssessment` and
  `assess_reconnected_request_receipt()`.
- A matching COMMITTED receipt requires exact request ID, request nonce, canonical
  digest, lease generation and policy epoch, plus a valid receipt ID and outcome
  digest. Its disposition is
  `REPLAY_COMMITTED_RECEIPT_NO_REDISPATCH`.
- IN_PROGRESS, UNKNOWN, NOT_FOUND and CONFLICT all remain BLOCKED with
  `HOLD_UNKNOWN_NO_REDISPATCH`.
- NOT_FOUND is deliberately not interpreted as proof that the operation never
  started. No status in this helper grants dispatch authority.

Receipt claims are caller-supplied synthetic data. The helper does not read, verify,
authenticate or commit a durable journal/receipt store.

### Design and regression tests

- Updated the lifecycle/replay/revocation design with reconnect fencing, retired
  nonce tombstone and exact receipt replay rules.
- Added tests for generation rollback/equality, nonce reuse, pipe-instance reuse,
  lease/policy drift, previous channel still open, non-fresh replacement channel,
  committed receipt replay-only disposition, receipt identity mismatch and all
  unresolved/absent receipt states.
- Added tests for retired nonce retention, idempotent close and rejection of a
  retired nonce on an active channel.

## 3. CI failures and corrections

The first test run exposed a fixture construction bug (duplicate keyword arguments)
and an ineffective nonce-reuse test because close had erased the nonce. Both findings
were retained and corrected by merging fixture overrides and preserving a retired
nonce tombstone in channel state.

- Initial source commit: `ddf821c38b6677948ee4b644bd0d5655b066bd20`.
- Reconnect/receipt tests first pass: `405f0dc02aebbf62578df2e0a6478e3564b3dbd8`.
- Fixture correction: `44a58903b2070019f8e2b04aa6fada670a6d5056`.
- Retired nonce source: `ac6f7310025e0a14be00aec1b2f55041372f5e40`.
- Active channel retired-nonce guard: `febaf5a7ee1c70f3720e8b47cb3e12b23ac6c5eb`.
- Retired nonce regressions: `ca6f1926c526e97904d4b9fe1f055a036e3d4d5f`.
- Design update: `68adef261174e0a780b54ccb8102c167163adc14`.

Final corrected workflow `48546937847` on test commit
`ca6f1926c526e97904d4b9fe1f055a036e3d4d5f` completed:
- Ubuntu: SUCCESS.
- Windows: SUCCESS.
- Windows PowerShell parser: SUCCESS.
- Synthetic JUnit gate fixtures: SUCCESS.
- Privileged runner fail-closed assertion: SUCCESS.
- R-04 regression suite: SUCCESS.

This CI validates deterministic Python logic only. It does not validate a real
durable receipt store, transactional dispatch boundary, native reconnect, or native
Windows process/pipe identity.

## 4. Remaining native and policy requirements

- Native Broker must mint generation and nonce; caller-supplied claims are not
  authority.
- Native implementation must persist replay fences/tombstones across Broker restart
  for the approved replay window.
- Receipt lookup must come from the authoritative durable journal, with atomic
  relation to side-effect dispatch and terminal receipt commit.
- UNKNOWN, IN_PROGRESS, NOT_FOUND and CONFLICT must remain held until authoritative
  reconciliation or a separately authorized recovery decision.
- No native receipt store, transactional dispatch, cryptographic nonce provider,
  native pipe adapter or process HANDLE implementation was added.

## 5. Gate status and non-actions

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
