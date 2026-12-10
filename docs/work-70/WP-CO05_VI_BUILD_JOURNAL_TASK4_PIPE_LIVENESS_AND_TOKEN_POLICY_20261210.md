# VI BUILD JOURNAL — TASK 4 PIPE LIVENESS AND TOKEN POLICY BOUNDARY

- Work: W70 / WP-CO05 / R-04 Windows Workspace Broker
- Date: 2026-12-10
- Role: VI — CODER / BUILD OWNER
- PR: #100
- Branch: `work/wp-co05-r04-windows-broker-20261209`

## 1. Audit findings

The latest review of the Named Pipe peer claim found two issues:

1. The claim model did not represent process liveness separately from pipe connection state. A connected pipe claim alone does not prove the client process remains alive at admission time.
2. A recent synthetic cross-binding check required the process primary token's TokenUser SID and AuthenticationId to equal the pipe impersonation token's values unconditionally. This is too strong as a generic Windows invariant: the client thread may itself be impersonating. The correct relation depends on the approved W14 operating mode and role/session policy, which Xu has not yet selected.

## 2. Changes

- Added required `process_alive: bool` to `NamedPipePeerClaim`.
- The assessment fails closed when the process-liveness claim is false or not a strict boolean.
- Retained independent format validation for process primary token and impersonation token user SID / AuthenticationId.
- Removed unconditional equality checks between those two token contexts.
- Added regressions for false process-liveness claim, independently valid but different token user SID, independently valid but different AuthenticationId, and malformed process-token SID.
- Updated the SCM/Named Pipe design: process liveness must come from the retained process HANDLE; token-context relationship is an explicit W14 policy decision reserved for Xu. Until approved, a mismatch is not silently accepted as authorization; admission remains subject to the unresolved policy gate.

The `process_alive` boolean remains a caller-supplied synthetic claim. It is not a native process-handle observation.

## 3. CI evidence and transparent failure

- Source commit: `5b767bf9401d966a5dd720c99e7a5efe605e9e2a`.
- Regression test commit: `25ade160a2508e59c8fcd17ea8484076c5b80d2f`.
- Design update: `5907c5865bb2d8453d389abe8e4317f4290980aa`.
- Run `48545097470` on source-only commit failed on Ubuntu: 21 tests failed because the test fixture had not yet been updated with the newly required `process_alive` field. The source behavior was not waived.
- Run `48545112831` on source + test commit completed SUCCESS on Ubuntu and Windows. Windows PowerShell parser, synthetic JUnit gate fixtures, fail-closed privileged-runner check and R-04 regression suite all succeeded.
- Run `48545186415` was triggered for the documentation commit; at journal creation its Ubuntu job was SUCCESS and Windows job was still running. It is not counted as complete CI evidence here.

Hosted CI validates deterministic synthetic claim logic only. It does not call GetNamedPipeClientProcessId, GetNamedPipeClientSessionId, OpenProcess, GetProcessTimes, GetExitCodeProcess/WaitForSingleObject, GetTokenInformation, ImpersonateNamedPipeClient or RevertToSelf. It is not LocalSystem or Windows 10 build 19045 native acceptance.

## 4. Xu review decisions still required

- W14 role and session policy.
- Whether W14 client threads may impersonate another identity.
- Approved relation between process primary token and pipe impersonation token, including TokenUser SID and AuthenticationId.
- Named Pipe endpoint DACL and ACE matrix.
- Service SID type, exact LocalService privilege allowlist and Trust Anchor remain unresolved.

No policy is selected by this journal.

## 5. Gate status and non-actions

- Layer A: IN PROGRESS.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Trust Anchor: NOT SELECTED.
- Service SID type / privilege allowlist: UNRESOLVED.
- W14 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

No native provider, service/account provisioning, token/pipe API, privilege/ACL/DACL/registry change, privileged runner execution, native acceptance, merge, deployment or gate opening was performed.

[KÝ: VI | CODER / BUILD OWNER]
