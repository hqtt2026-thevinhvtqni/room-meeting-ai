# VI BUILD JOURNAL — TASK 4 PIPE STATE CROSS-CONSISTENCY ADDENDUM

- Work: W70 / WP-CO05 / R-04 Windows Workspace Broker
- Task: 4
- Date: 2026-12-10
- Role: VI — CODER / BUILD OWNER
- Parent PR: #100
- Branch: `work/wp-co05-r04-windows-broker-20261209`

## 1. Follow-up audit findings

After the initial watermark fix, a second review compared the transition validator
with the channel-close validator.

Two remaining consistency gaps were found:

1. The transition validator only rejected history longer than `last_sequence`, but
   the current synthetic model retains every accepted request for a channel, starts
   at sequence zero, and blocks at its 4,096-entry history capacity. Therefore, a
   history shorter than the sequence watermark is also inconsistent. The correct
   invariant for this model is exact equality:
   `len(accepted_requests) == last_sequence`.
2. `close_pipe_channel()` accepted zero for connection generation, lease generation
   and policy epoch, while request assessment requires all three generations to be
   positive.

## 2. Changes

- `assess_pipe_channel_request()` now rejects both underfilled and overfilled
  accepted-history state unless history length exactly equals the sequence watermark.
- `close_pipe_channel()` enforces the same exact history/watermark equality.
- `close_pipe_channel()` now requires positive DWORD-bounded connection generation,
  lease generation and policy epoch; sequence remains a nonnegative DWORD.
- Added regressions for history shorter than watermark, close-time underfilled history,
  and zero-valued lifecycle generation fields.
- All checks remain pure synthetic claim validation. No native Windows authority is
  inferred.

## 3. Commits and hosted CI

- Exact history/watermark source fix:
  `9566498b950fe16bd4a2c9332393f339d7b45db1`
- Underfilled history regression:
  `20dcd7a8a65d096ef07e791051a175c1a5920fdc`
- Close generation-bound source fix:
  `ffc9777b1f643b7c4eafd286a925986ba3810d9e`
- Positive-generation regression:
  `1c13a8ec8064356d193350c9956fe09904c5f23d`
- Latest complete hosted CI run:
  `48543894744`, head `1c13a8ec8064356d193350c9956fe09904c5f23d`.
  Ubuntu: SUCCESS. Windows: SUCCESS. Windows PowerShell parse, synthetic JUnit
  gate fixtures, fail-closed runner check and R-04 regression suite all completed
  successfully.

Hosted CI is not native LocalSystem acceptance. It does not prove actual SCM queries,
retained process/token handles, Named Pipe PID/session derivation, impersonation,
revert, LocalService provisioning, ACL correctness under privileged execution, or
Windows 10 build 19045 acceptance.

## 4. Gate status and non-actions

- Layer A: IN PROGRESS.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Trust Anchor: NOT SELECTED.
- Service SID type and exact privilege allowlist: unresolved.
- W14 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

No service/account provisioning, native token/pipe/SCM integration, privilege,
ACL/DACL/registry changes, privileged runner execution, native acceptance, merge,
deployment, or gate opening was performed.

[KÝ: VI | CODER / BUILD OWNER]
