# Work 28 — F02 POSIX process-exit crash recovery evidence

**Evidence ID:** XU-W28-F02-POSIX-PROCESS-EXIT-CI-20261214-001  
**Date:** 2026-12-14  
**Repository:** hqtt2026-thevinhvtqni/room-meeting-ai  
**Branch:** xu/w28-f02-integration-candidate-20261214  
**Tested commit:** c5b37e5f191caf5f16f42ae554c86bc1dd19af0d  
**PR:** #108 — Draft / review-only

## 1. Process-exit tests

Extended \`05_TEST/test_sandbox_upload_posix_ledger_lifecycle_recovery.py\` with subprocess tests that call \`os._exit(0)\` while the per-upload flock is still held. The operating system closes process descriptors and releases the lock; a fresh process then runs recovery.

Three tests passed:

1. Process exits after no-replace destination hard-link publication and destination-directory fsync, before Ledger published-identity binding. Recovery verifies the staging/destination same-inode anchor, binds identity, verifies SHA-256/size, removes staging and completes.
2. Process exits after published identity is recorded and staging is unlinked/flushed, before COMPLETED commit. Recovery verifies the ledger-bound destination and completes.
3. Process exits after ABORT staging unlink and parent-directory fsync, before ABORTED/quota terminal transaction. Recovery observes exact leaf ENOENT under the still-available parent and commits ABORTED/quota release once.

These are real process-exit tests against a temporary POSIX filesystem and SQLite ledger. They are not power-loss or storage-controller durability tests.

## 2. Exact-SHA CI result

GitHub Actions workflow run **#567**  
Run ID: \`49199856742\`  
URL: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/actions/runs/49199856742  
Head SHA: \`c5b37e5f191caf5f16f42ae554c86bc1dd19af0d\`  
Conclusion: **SUCCESS**

| Job | Result |
|---|---|
| Work 28 unit/regression + full pytest suite | SUCCESS |
| Execution Host lifecycle — Linux | SUCCESS |
| Execution Host lifecycle — Windows | SUCCESS |
| Immutable exact-SHA source artifact build/extract/retest | SUCCESS |
| Automatic E2E gate report | SUCCESS |

Full pytest suite: **489 passed, 238 subtests passed**. All three new process-exit tests report \`ok\`.

Extracted immutable source artifact independently retested with unittest discovery: **407 tests, OK**.

Artifacts:
- Source artifact: \`work28-source-artifact-4cb1a984fda0ca72880fe42e78e658d6e9a54df7\`, SHA-256 \`059d1c37d0c52fa2d24ead929a06c7f70aa017a993b8ffca2e18a8a4a04f224b\`.
- Auto E2E report: \`work28-auto-e2e-report-49199856742\`, SHA-256 \`fca9e7af459ede08975b0fcd9c1d9dbf625a3751f750b37732c2aaf862ec34f2\`.

## 3. Scope and gate

The tests prove recovery behavior at three selected process-exit boundaries while the per-upload lock is held. They do not prove sudden power loss, hardware write-cache behavior, full filesystem fault injection, hostile rename/ACL attacks, native Windows upload filesystem behavior, deployed Core authorization or MCP 8030 wiring.

The automatic E2E report remains:
- Deployed MCP 8030 → Core → Runtime E2E: **BLOCKED**
- Execution Gate: **CLOSED**
- Release: **NOT RELEASED**

F02 remains **PARTIAL / NOT VERIFIED** pending power-loss/filesystem fault injection, lock contention/adversarial races, BEGIN crash recovery coverage and independent review. F01/F03/F04 remain blocked. PR #108 remains Draft/review-only and unmerged.
