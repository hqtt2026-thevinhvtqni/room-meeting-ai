# VI BUILD JOURNAL — TASK 4 PIPE INSTANCE / PEER CROSS-BINDING

- Work: W70 / WP-CO05 / R-04 Windows Workspace Broker
- Date: 2026-12-10
- Role: VI — CODER / BUILD OWNER
- PR: #100
- Branch: `work/wp-co05-r04-windows-broker-20261209`

## 1. Audit finding

The channel lifecycle state tracked a Broker-local connection generation and nonce,
while the peer claim separately carried a pipe-instance identifier. No single pure
assessment cross-checked that both observations referred to the same pipe instance.
A stale or substituted pipe-instance claim could therefore remain internally
unbound across those two synthetic models.

## 2. Changes

- Added required `pipe_instance_id` to `PipeChannelState`.
- Added `PipePeerBindingAssessment` and
  `assess_pipe_channel_peer_binding(channel, peer)`.
- The new assessment rejects a closed channel, invalid channel instance identifier,
  invalid peer claim, dead-process claim, or mismatch between channel and peer
  pipe-instance identifiers.
- Request assessment and channel-close validation now also validate the channel's
  pipe-instance identifier.
- Added tests for matching/mismatched pipe-instance IDs, closed channel, dead peer,
  empty/whitespace/control-character instance IDs.
- Updated the lifecycle design to require the channel and peer observation to carry
  the same server-recorded pipe-instance identity.

This is a pure synthetic cross-binding check. The instance identifier remains a
caller-provided string in Python; it is not derived from a kernel pipe HANDLE, and
the function does not authenticate a client or prove connection-generation
monotonicity.

## 3. CI history and corrections

- Source: `511118f28664c03f763362bafe06fd2880cf7f51`.
- Peer-binding test first pass: `3c47a565c62e95cb35a79b4f1cd48ad3ac13fc36`.
- Fixture completion: `61a2308293ac8f9cddc2e7307df0d4fc0663d1d3`.
- Channel instance validation source: `f2740fa29c0cc37eb635a459dbf34a7fcdf93d5a`.
- Invalid instance tests: `90f271aaab293927730f78d1e2b1b427992149de`.
- NUL control-character test correction: `6c230fa3822da0a6fb74e667ba4c48b9038e391c`.
- Lifecycle design: `9b67863521833738da3265203cfd0e54ad0d32d2`.

Failures retained transparently:
- Runs `48545573763` and `48545584910` failed because existing direct PipeChannelState fixtures had not all been updated with the newly required pipe-instance field. The missing fixtures were then updated.
- Run `48545697215` failed one control-character test because the fixture encoded a literal backslash sequence instead of an actual NUL escape. The test was corrected.

Corrected source/test CI run `48545897839` on test commit
`6c230fa3822da0a6fb74e667ba4c48b9038e391c` completed:
- Ubuntu: SUCCESS.
- Windows: SUCCESS.
- Windows PowerShell parser: SUCCESS.
- Synthetic JUnit gate fixtures: SUCCESS.
- Privileged runner fail-closed assertion: SUCCESS.
- R-04 regression suite: SUCCESS.

## 4. Native limitations

Hosted CI is not LocalSystem and does not derive the pipe-instance identity from a
real pipe HANDLE. It does not prove Named Pipe client PID/session, process HANDLE
liveness, token identity, impersonation/revert, DACL or native race resistance.
Windows 10 build 19045 native acceptance remains NOT RUN.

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

No native provider, service/account provisioning, privilege/ACL/DACL/registry change,
privileged runner execution, native acceptance, merge, deployment or gate opening
was performed.

[KÝ: VI | CODER / BUILD OWNER]
