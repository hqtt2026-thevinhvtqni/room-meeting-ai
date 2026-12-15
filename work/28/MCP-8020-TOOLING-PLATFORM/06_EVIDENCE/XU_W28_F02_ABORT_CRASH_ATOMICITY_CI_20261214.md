# Work 28 — F02 ABORT crash-boundary and exact-SHA CI evidence

**Evidence ID:** XU-W28-F02-ABORT-CRASH-ATOMICITY-CI-20261214-001  
**Date:** 2026-12-14  
**Repository:** hqtt2026-thevinhvtqni/room-meeting-ai  
**Branch:** xu/w28-f02-integration-candidate-20261214  
**Tested commit:** df816b9e0e13da3611ac593b2e82ac8e17f363c0  
**PR:** #108 — Draft / review-only

## 1. Change delivered

Added:

\`05_TEST/test_sandbox_upload_ledger_v2_abort_crash_atomicity.py\`

The test module adds three behavioral SQLite ledger tests:

1. A child process persists \`ABORTING\` and exits immediately; a reopened ledger verifies the state, completes terminal recovery, releases quota exactly once, and rejects replay.
2. A child process commits \`ABORTED\` and exits immediately; a reopened ledger verifies terminal state and quota consistency.
3. An injected quota-release failure verifies that terminal state, quota release and audit write roll back together; a subsequent retry completes.

These are process-exit/reopen and SQLite transaction tests. They do **not** simulate power loss, filesystem unlink durability, filesystem faults, multiprocess filesystem locking, or the complete MCP upload runtime.

## 2. Exact-SHA CI result

GitHub Actions workflow run **#557**  
Run ID: \`49198734595\`  
URL: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/actions/runs/49198734595  
Head SHA: \`df816b9e0e13da3611ac593b2e82ac8e17f363c0\`  
Conclusion: **SUCCESS**

| Job | Result |
|---|---|
| Work 28 unit/regression + full pytest suite | SUCCESS |
| Execution Host lifecycle — Linux | SUCCESS |
| Execution Host lifecycle — Windows | SUCCESS |
| Immutable exact-SHA source artifact build/extract/retest | SUCCESS |
| Automatic E2E gate report | SUCCESS |

The full pytest log reports **479 passed, 238 subtests passed**. The three new ABORT crash/atomicity tests each report \`ok\` in the exact-SHA job log.

Artifacts:
- Source artifact: \`work28-source-artifact-6b2bab7a925abb8089fe84893c6e2e3b38cc5e40\`, SHA-256 \`207d0f4b49408d9a6b8228a06165b63898f5d55bf9438b24f57b174b9e382dbd\`.
- Auto E2E report: \`work28-auto-e2e-report-49198734595\`, SHA-256 \`0dd3ce4a6dc674ed3a0da046c689239e120b13095d55d134b1c1a5e9b8ad54d6\`.

## 3. Interpretation and remaining gates

CI #557 proves the tested source and the stated CI test scopes pass on the exact PR head SHA. It does not prove the deployed upload service or full filesystem lifecycle.

The automatic E2E report remains:
- Deployed MCP 8030 → Core → Runtime E2E: **BLOCKED**
- Execution Gate: **CLOSED**
- Release: **NOT RELEASED**

Remaining F02 work includes filesystem crash/fault injection around staging unlink and directory flush, FINALIZE crash windows, BEGIN recovery/quota reconciliation, filesystem lock contention and independent review. F01 remains blocked on trusted ancestor/ACL and lock-root provenance plus native Windows handle-relative backend. F03 remains blocked on dedicated Core upload capability and one-time FINALIZE permit. F04 remains blocked on MCP 8030 tool registration/provider wiring and live process/tools-list parity.

## 4. Decision

Record the behavioral SQLite ABORT crash/rollback coverage as **PASS for the tested scope only**. Keep F02 **PARTIAL / NOT VERIFIED** overall. Keep PR #108 Draft/review-only; do not merge. Do not open Execution Gate or release.
