# Work 28 — F02 cross-process upload lock serialization evidence

**Evidence ID:** XU-W28-F02-CROSS-PROCESS-LOCK-CI-20261214-001  
**Date:** 2026-12-14  
**Repository:** hqtt2026-thevinhvtqni/room-meeting-ai  
**Branch:** xu/w28-f02-integration-candidate-20261214  
**Tested commit:** 1acd18208a9bf1e4909738af5736ed8b062f70cc  
**PR:** #108 — Draft / review-only

## 1. Test added

Extended \`05_TEST/test_sandbox_upload_posix_ledger_lifecycle_recovery.py\` with \`test_same_upload_lock_serializes_two_independent_processes\`.

Two independent child processes use the same separately provisioned lock root and upload ID:
- Process A acquires the upload lock, signals entry and waits while retaining the lock.
- Process B attempts to acquire the same upload lock.
- The parent verifies B has not entered the critical section while A holds the lock.
- The parent releases A; B must then acquire the lock and complete.

The test passes on the POSIX CI runner. It demonstrates same-upload cross-process serialization for the tested flock-based lock implementation and test lock root. It does not prove hostile lock-root replacement races, cross-host/distributed locking, or production lock-root trust.

## 2. Exact-SHA CI result

GitHub Actions workflow run **#577**  
Run ID: \`49200940242\`  
URL: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/actions/runs/49200940242  
Head SHA: \`1acd18208a9bf1e4909738af5736ed8b062f70cc\`  
Conclusion: **SUCCESS**

| Job | Result |
|---|---|
| Work 28 unit/regression + full pytest suite | SUCCESS |
| Execution Host lifecycle — Linux | SUCCESS |
| Execution Host lifecycle — Windows | SUCCESS |
| Immutable exact-SHA source artifact build/extract/retest | SUCCESS |
| Automatic E2E gate report | SUCCESS |

Full pytest suite: **492 passed, 238 subtests passed**. The cross-process lock test and both fsync-failure recovery tests report \`ok\`.

Extracted immutable source artifact independently retested with unittest discovery: **410 tests, OK**.

Artifacts:
- Source artifact: \`work28-source-artifact-ecb8a4d6d38c5ec19508e62ce1682225d115f7c8\`, SHA-256 \`10501cfbf372457db6973f7f96d37e6f63b9151a1dc2f8878d510cbc8c6efd10\`.
- Auto E2E report: \`work28-auto-e2e-report-49200940242\`, SHA-256 \`cd0b8e54a2efe74db28b03803020743379ccc22ea2a59f9830af0be7d0938027\`.

## 3. Gate and limitations

This verifies one same-upload cross-process lock serialization case on a temporary POSIX lock root. It does not prove lock-root replacement/race resistance, adversarial ACL/ancestor trust, cross-host locking, native Windows upload filesystem behavior, or deployed MCP/Core execution.

Automatic E2E remains:
- Deployed MCP 8030 → Core → Runtime: **BLOCKED**
- Execution Gate: **CLOSED**
- Release: **NOT RELEASED**

F02 remains **PARTIAL / NOT VERIFIED** pending BEGIN recovery crash/fault coverage, broader filesystem fault injection, lock-root replacement and adversarial concurrency tests, power-loss/storage tests and independent review. F01/F03/F04 remain blocked. PR #108 remains Draft/review-only and unmerged.
