# Work 28 — F02 POSIX Ledger lifecycle recovery integration evidence

**Evidence ID:** XU-W28-F02-POSIX-LEDGER-RECOVERY-CI-20261214-001  
**Date:** 2026-12-14  
**Repository:** hqtt2026-thevinhvtqni/room-meeting-ai  
**Branch:** xu/w28-f02-integration-candidate-20261214  
**Tested commit:** 37ee8bc35b43cbae2ae40f6212d315658128b876  
**PR:** #108 — Draft / review-only

## 1. Test added

\`05_TEST/test_sandbox_upload_posix_ledger_lifecycle_recovery.py\`

The suite uses a temporary owner-controlled POSIX sandbox, real directory/file descriptors, actual no-replace hard-link publication and directory fsync, plus SQLite Ledger V2. The lock root is separately provisioned outside the Work content root.

Seven integration cases passed:

1. Recover an unrecorded published destination only when the staging name anchors the same inode; readback SHA-256/size, identity binding, staging cleanup and COMPLETED transition all succeed.
2. Recover after published identity is durably recorded and staging cleanup has already happened.
3. Refuse republish when the Ledger binds a final identity but the destination is missing; keep FINALIZING and quota reserved.
4. If the staging parent is unavailable during FINALIZE recovery, do not mark COMPLETED or release quota.
5. ABORT recovery removes the exact staging inode and releases quota.
6. Exact leaf ENOENT after staging cleanup is accepted and ABORT can complete.
7. Missing staging parent is not treated as missing leaf; retain ABORTING and quota reservation.

## 2. Exact-SHA CI

GitHub Actions workflow run **#562**  
Run ID: \`49199300824\`  
URL: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/actions/runs/49199300824  
Head SHA: \`37ee8bc35b43cbae2ae40f6212d315658128b876\`  
Conclusion: **SUCCESS**

| Job | Result |
|---|---|
| Work 28 unit/regression + full pytest suite | SUCCESS |
| Execution Host lifecycle — Linux | SUCCESS |
| Execution Host lifecycle — Windows | SUCCESS |
| Immutable exact-SHA source artifact build/extract/retest | SUCCESS |
| Automatic E2E gate report | SUCCESS |

Full pytest suite: **486 passed, 238 subtests passed**. All seven new POSIX/SQLite lifecycle integration tests report \`ok\`.

The extracted immutable source artifact was independently retested with unittest discovery: **404 tests, OK**.

Artifacts:
- Source artifact: \`work28-source-artifact-8868b6a029a37018694d1b66740810d0ae8a7ee4\`, SHA-256 \`18894e043dda7d6541e1578adf85f7d0ec88951b92e8280774f956f161de2173\`.
- Auto E2E report: \`work28-auto-e2e-report-49199300824\`, SHA-256 \`58e817c34eea7e30397477576b28d887014fc16d5fbf0e078feeb24bb2fd5d21\`.

## 3. Scope limitations

These tests establish behavior of the isolated POSIX adapter and SQLite lifecycle candidates under a temporary test root. They do not prove:
- production Sandbox root ancestry trust, ACL/effective access, or independent lock-root provisioning/attestation;
- power-loss durability or adversarial concurrent filesystem rename/replace races;
- native Windows handle-relative filesystem implementation;
- live Core authorization, MCP 8030 tool registration/provider wiring, deployed process identity or Grok ↔ Manus binary upload E2E.

## 4. Gate interpretation

The automatic E2E report remains:
- Deployed MCP 8030 → Core → Runtime E2E: **BLOCKED**
- Execution Gate: **CLOSED**
- Release: **NOT RELEASED**

F02 is improved with behavioral SQLite crash/rollback tests and real POSIX filesystem/ledger recovery integration tests, but remains **PARTIAL / NOT VERIFIED** pending broader fault injection, power-loss/restart coverage, lock contention/adversarial tests and independent review. F01, F03 and F04 remain blocked.

PR #108 remains Draft/review-only. Do not merge or release.
