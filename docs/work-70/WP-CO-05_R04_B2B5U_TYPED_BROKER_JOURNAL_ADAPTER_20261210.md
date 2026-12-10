# WP-CO-05 R-04 — B2b.5U Typed Broker-to-Journal Adapter

Date: 2026-12-10
Task: 4
Status: SOURCE + TESTS + CI WORKFLOW UPDATED; CI READBACK PENDING
Parent: PR #100 / `work/wp-co05-r04-windows-broker-20261209`

## 1. Implemented

Added `execution_host/r04_broker_journal_adapter.py` with
`commit_validated_ipc_request(journal, binding, request)`.

The adapter:
- accepts typed `PeerBinding` and `Request` objects, not caller-supplied hash strings;
- validates the request shape and compares every durable request field to the binding tuple;
- requires the IPC peer identity to equal the W14 process identity in the binding;
- derives the canonical durable binding fingerprint internally;
- derives the canonical request digest internally;
- routes ACQUIRE sequence 1 through `create_request()`;
- routes USE / FINALIZE_BEGIN / FINALIZE_COMMIT / REVOKE through `commit_request()`;
- reads the current journal head and checks Grant, Execution, policy epoch, generation and exact next sequence before the append;
- rejects RELEASE and RECOVER; those operations require separate OS/resource/evidence lifecycle controls and are not generic receipt commits.

Source commit: `16ab4fcb32259ee932fa74bd765fbf2afe56fa84`.

## 2. Regression coverage

Added `tests/test_w14_r04_broker_journal_adapter.py` for:
- receipt-bearing ACQUIRE and exact digest persistence;
- subsequent USE against the current durable head;
- mismatch in each of the ten durable request-binding fields;
- mismatched W14 peer process identity;
- ACQUIRE sequence fencing;
- RELEASE / RECOVER rejection;
- non-next sequence rejection without journal mutation.

Test commit: `063218e01bc2c88f50141c858dcc3967c5e72797`.
Test exception-type correction: `44f6724120b4e2873eb78ed94e24f242204c7699`.

The workflow `.github/workflows/w14-r04-http-gate.yml` was updated to run both
canonical digest and typed adapter tests:
- workflow update for digest tests: `698826e44ca4b463e80f4c0373bf06ac50d7ea8c`;
- workflow update for adapter tests: `d18010b53a0326332a582d576cfc4f8db579ec78`.

## 3. Explicit trust boundary

This is a typed structural adapter, not a Windows authentication implementation.
It cannot prove that the supplied PeerBinding or ProcessIdentity came from:
- a server-side Named Pipe client PID lookup;
- an opened process handle with verified creation time and image file identity;
- the impersonated client token and SID/session;
- trusted Machine enrollment / Core Authority grant and policy state;
- a handle-verified Snapshot, Workspace root or Job Object.

The future native Broker IPC listener must source those values from trusted OS APIs and Core-authoritative records before calling this adapter. A Python caller can still fabricate the dataclasses; the helper does not confer trust.

The adapter also does not dispatch workers, authorize capabilities, perform external exactly-once side effects, release a Job Object, resume after restart, or establish a cryptographic MAC/signature. SHA-256 here is an unkeyed consistency digest.

## 4. Remaining integration work

- The new adapter is callable and testable but has not yet been wired into a running Windows Named Pipe Broker.
- The legacy journal methods remain public and can still be called directly by other code. A production boundary must expose only the typed adapter to untrusted request handlers and keep raw journal APIs private to the Broker module.
- ACQUIRE and the four supported lifecycle operations are routed through receipt-bearing journal APIs in the adapter. Actual application call sites and native IPC transport are not yet connected.
- Need independent review of canonical field coverage, concurrency/replay behavior, and integration call sites.

## 5. Verification / safety

- B2b.5T canonical helper CI #362 / run `48519431894`: Ubuntu and hosted Windows Python 3.12 SUCCESS, including the canonical digest regression file. This is not Windows 10 build 19045 LocalSystem acceptance.
- B2b.5U adapter suite: workflow target updated; CI for adapter tests pending readback.
- No merge, deployment, PC write, service install, ACL/privilege change, or worker dispatch.
- W14 HTTP 503 remains CLOSED; G1 CLOSED; Layer B BLOCKED; Layer C NOT RUN.
- Native Windows 10 build 19045 LocalSystem acceptance remains NOT RUN.
- PR #100 remains OPEN / DRAFT / UNMERGED.

[KÝ: XU | COORDINATOR]


## 6. B2b.5V — Typed lost-response reconciliation

Added `reconcile_validated_ipc_request(journal, binding, request)` to the same adapter module. It repeats structural binding validation and canonical digest derivation, constructs a `RequestIntent`, then delegates to the journal's verified, read-only `reconcile_request()`.

Regression tests now prove:
- lost ACQUIRE response returns exact `COMMITTED_MATCH` without a second genesis write;
- lost USE response returns exact `COMMITTED_MATCH`;
- changing a request payload field while reusing request ID / nonce yields `SEQUENCE_CONFLICT`;
- historical ACQUIRE receipt may be matched after restart, while lease state remains `UNKNOWN` and fenced.

Source commit: `983e79dff4b0aabee2baea922477537d9f65350c`.
Test commit: `d051eb3e71b6440bb6746d6cce5a90db523dc5fb`.

### CI evidence and correction record

- CI #365 / run `48519859067`: FAILED on Ubuntu and Windows. All 14 failures were test assertions expecting `ValueError`, while the journal correctly raises `JournalError(RuntimeError)` for a missing lease. This was a test expectation defect; adapter behavior was not implicated.
- Corrected test exception expectations in commit `44f6724120b4e2873eb78ed94e24f242204c7699`.
- CI #366 / run `48519885392`: SUCCESS on Ubuntu and Windows for the typed adapter test suite.
- CI #367 / run `48519957232`: SUCCESS on Ubuntu and Windows; Ubuntu: 384 passed / 10 skipped; Windows hosted: 385 passed / 9 skipped. Includes adapter, canonical digest, and the full R-04 gate test selection before the read-only typed reconciliation addition.
- CI #368 / run `48520117009`: SUCCESS on Ubuntu and Windows for the read-only reconciliation source commit.
- CI #369 / run `48520151841`: SUCCESS on Ubuntu and Windows for the reconciliation regressions. Ubuntu: 384 passed / 10 skipped; Windows hosted: 385 passed / 9 skipped.

CI #369 is the latest source/test evidence for B2b.5U/V. Hosted Windows remains distinct from the required Windows 10 build 19045 LocalSystem acceptance.

## 7. Current boundary

B2b.5T canonical derivation, B2b.5U typed journal adapter and B2b.5V typed lost-response reconciliation are SOURCE + TEST + HOSTED CI VERIFIED. The native Windows Broker / Named Pipe server still does not call these functions; no trusted OS peer acquisition or Core Authority integration is implemented by these helpers. Raw journal APIs remain accessible to in-process callers, so the production broker module must enforce a single trusted entry path. No end-to-end Broker/worker integration or Native Windows 10 acceptance claim is made.


## 8. B2b.5W — IPC text bounds and lifecycle coverage

Hardened the pure IPC shape contract with bounded text fields and control-character rejection:
- request ID <= 128 characters;
- nonce and channel nonce <= 256 characters;
- other protocol identifiers <= 256 characters;
- image file identity <= 512 characters;
- resource ID <= 512 characters;
- process SID must have canonical `S-1-...` shape and remain within the Windows SID text bound;
- control characters are rejected before canonical serialization.

Source commit: `811eb0c37c868563aa47fb3a33dd39f6caa5b97a`.
Tests commit: `3100bb44f00648923ddb7a0a6e4b1b8d94bcc79d`.
A test fixture initially encoded the two literal characters backslash+n instead of an actual newline; CI #373 / run `48520647433` correctly reported one failed regression on Ubuntu and Windows. The fixture was corrected in `408c40ab840f65c34d5cf2d9e851e7a046684e1`. No source defect was identified by that failure. CI for the corrected fixture is pending.

Additional adapter lifecycle coverage for FINALIZE_BEGIN, FINALIZE_COMMIT and REVOKE was added in commit `5bd01c2458938699de7805b8f65c8ac4092b2786`; CI #371 / run `48520421587` completed SUCCESS on Ubuntu and Windows.

The IPC bounds are defense-in-depth for typed objects only. The native Named Pipe server must still enforce a maximum frame size before allocating/parsing the request, authenticate the peer through OS APIs, and reject malformed/oversized wire payloads before constructing these dataclasses.


## 9. B2b.5W CI readback — corrected bounded-text fixture

CI #376 / run `48520910877`, head `323f0df531609b8527973af8de3d779ae992334a`: SUCCESS on both hosted runners.
- Ubuntu Python 3.12: 392 passed / 10 skipped.
- Windows hosted Python 3.12: 393 passed / 9 skipped.
- Includes bounded IPC text validation, canonical digest, typed journal adapter, lost-response reconciliation, full R-04 regression selection, PowerShell acceptance gate parsing and fail-closed runner checks.

The preceding #373 failure was caused by the test fixture encoding a literal backslash+n instead of a newline; the corrected fixture now exercises the intended control-character rejection. The source implementation rejects control characters as designed.

This remains hosted CI, not native Windows 10 build 19045 LocalSystem acceptance.
