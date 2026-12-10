# VI BUILD JOURNAL — TASK 4 REQUEST RECEIPT SEMANTICS BOUNDARY

- Work: W70 / WP-CO05 / R-04 Windows Workspace Broker
- Date: 2026-12-10
- Role: VI — CODER / BUILD OWNER
- PR: #100
- Branch: `work/wp-co05-r04-windows-broker-20261209`

## 1. Independent cross-check finding

Compared the new reconnect receipt helper against the existing B2b.6A Broker
Admission and Side-Effect Boundary contract. That contract explicitly distinguishes
a committed lease-lifecycle request receipt from worker creation, external
side-effect completion, Job Object state, evidence finalization and lease release.

The new helper initially used the field name `outcome_digest` and disposition
`REPLAY_COMMITTED_RECEIPT_NO_REDISPATCH`. Although it did not grant dispatch
authority, those names could be misread as evidence of worker/side-effect outcome.
That semantic ambiguity has been removed.

## 2. Corrections

- Renamed `DurableReceiptClaim.outcome_digest` to `receipt_digest`.
- Renamed the successful disposition to
  `REPLAY_COMMITTED_REQUEST_RECEIPT_NO_REDISPATCH`.
- Clarified in the helper docstring and lifecycle design that the receipt is only
  the committed lease-lifecycle request receipt.
- Explicitly stated it does not prove worker creation, side-effect completion,
  Job Object state, evidence finalization or lease release; those require separate
  Broker-owned stage evidence and verifiers.
- Kept IN_PROGRESS, UNKNOWN, NOT_FOUND and CONFLICT blocked. NOT_FOUND alone is
  never interpreted as proof that a side effect did not start.

No dispatch, operation result or release behavior was implemented.

## 3. CI evidence and correction history

- Source naming correction: `2206515fdcabd8d10248630d89983ffb432fb9cf`.
- Test correction: `21573868f01fb0b1a501704b501263fe4d19c901`.
- Source-only run `48547474243` failed on Ubuntu because tests still passed the old
  `outcome_digest` keyword after the source rename. This was a source/test sequencing
  mismatch, not hidden or waived.
- Corrected source + test run `48547497033` completed Ubuntu SUCCESS and Windows
  SUCCESS. Windows PowerShell parser, synthetic JUnit fixtures, privileged-runner
  fail-closed check and R-04 regression suite all succeeded.
- Documentation crosswalk updates:
  - `e3caa608cb1257cc868b99ea9665c68c6d888d84`
  - `d639883aa3b2529736f5058974f0352c30c700c1`
- Documentation-triggered workflow runs were still in progress when this journal
  was authored; they are not counted as completed evidence.

## 4. Boundaries

The receipt helper still consumes a caller-supplied synthetic projection. It does
not query or authenticate the authoritative SQLite journal, prove transaction
atomicity with dispatch, or validate any worker-side effect. Hosted CI does not
provide native Windows service/pipe/process evidence.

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
