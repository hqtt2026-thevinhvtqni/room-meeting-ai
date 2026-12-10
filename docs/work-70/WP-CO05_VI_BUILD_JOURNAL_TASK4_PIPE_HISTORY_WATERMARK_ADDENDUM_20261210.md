# VI BUILD JOURNAL — TASK 4 PIPE HISTORY / SEQUENCE WATERMARK ADDENDUM

- Work: W70 / WP-CO05 / R-04 Windows Workspace Broker
- Task: 4
- Date: 2026-12-10
- Role: VI — CODER / BUILD OWNER
- Parent PR: #100
- Branch: `work/wp-co05-r04-windows-broker-20261209`

## 1. Source audit finding

A cross-consistency audit of the synthetic Named Pipe channel lifecycle found that
`assess_pipe_channel_request()` validated each accepted-history tuple and checked
request sequence progression, but did not require the number of accepted-history
entries to be less than or equal to the channel's `last_sequence` watermark.

Consequently, a caller-supplied channel claim with one accepted request and
`last_sequence = 0` could pass the history checks if the next request used sequence
1. This is internally inconsistent state and must fail closed.

## 2. Change

Added a fail-closed predicate:
- When history structure is otherwise valid and the sequence watermark is an integer,
  reject if `len(accepted_requests) > last_sequence`.
- Blocker: `pipe_accepted_request_history_sequence_invalid`.
- A blocked assessment returns no `next_channel`; the input immutable state is not
  advanced.

Added regression test:
`test_pipe_channel_rejects_history_ahead_of_sequence_watermark`.

## 3. Commits and CI evidence

- Source fix: `dbe8e211c9567d7b40d6a759d8f6aedd5c631dae`
- Regression test: `a41346dc14c77612147bb735c8e2590756a61ece`
- GitHub Actions run: `48543418466`, head `a41346dc14c77612147bb735c8e2590756a61ece`.
- Ubuntu job: SUCCESS.
- Windows hosted job: SUCCESS, including PowerShell parse, synthetic JUnit gate
  fixtures, fail-closed runner check, and R-04 regression test step.

A second push run `48543408993` for the source-fix commit also completed the Ubuntu
suite and Windows regression-test step successfully; the test-commit run above is
the complete evidence for the source plus regression test together.

CI is hosted regression evidence only. The Windows runner is not LocalSystem; this
does not prove actual SCM/token/Named Pipe authentication, impersonation, service
identity, privileged provisioning, or native Windows 10 build 19045 acceptance.

## 4. Gate status and non-actions

- Layer A: IN PROGRESS.
- Layer B: BLOCKED.
- Layer C: NOT RUN.
- Trust Anchor: NOT SELECTED.
- Service SID type and exact privilege allowlist: unresolved.
- W14 HTTP 503: CLOSED.
- G1: CLOSED.
- PR #100: OPEN / DRAFT / UNMERGED.

No service/account provisioning, token or pipe native API integration, privilege,
ACL/DACL/registry change, privileged runner execution, native acceptance, merge,
deployment, or gate opening was performed.

[KÝ: VI | CODER / BUILD OWNER]
