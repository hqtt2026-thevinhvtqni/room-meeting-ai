# Work 28 — F02 durable-absence fsync remediation evidence

**Evidence ID:** XU-W28-F02-DURABLE-ABSENCE-FSYNC-CI-20261214-001  
**Date:** 2026-12-14  
**Repository:** hqtt2026-thevinhvtqni/room-meeting-ai  
**Branch:** xu/w28-f02-integration-candidate-20261214  
**Tested commit:** 0be155cc07a9ff748858c97cc31e1581e433bde3  
**PR:** #108 — Draft / review-only

## 1. Finding and remediation

Source review found that ABORT and FINALIZE recovery treated exact leaf ENOENT under an opened staging parent as sufficient to proceed to terminal Ledger state. That was not enough if a prior unlink removed the leaf but its parent-directory fsync failed: the namespace showed absence, but durable absence had not yet been established.

Updated \`recover_aborting_handle_upload_v2\` and \`recover_finalizing_handle_upload_v2\` to always flush the validated staging parent after checking the leaf, including when the leaf is already absent. A flush failure propagates and prevents ABORTED/COMPLETED and quota release.

## 2. Fault-injection tests

Added two behavioral tests to \`05_TEST/test_sandbox_upload_posix_ledger_lifecycle_recovery.py\`:

1. ABORT: inject a failure on the staging-parent fsync after unlink has removed the leaf. First recovery leaves ABORTING and quota reserved. A second recovery must fsync that same parent before committing ABORTED and quota release.
2. FINALIZE: inject the same failure after staging unlink with a ledger-bound published destination. First recovery leaves FINALIZING and quota reserved. A second recovery must fsync the staging parent before committing COMPLETED.

Both tests assert that the subsequent recovery actually calls fsync on the validated staging-parent inode, not merely on the lock root.

## 3. Exact-SHA CI

GitHub Actions workflow run **#572**  
Run ID: \`49200338070\`  
URL: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/actions/runs/49200338070  
Head SHA: \`0be155cc07a9ff748858c97cc31e1581e433bde3\`  
Conclusion: **SUCCESS**

| Job | Result |
|---|---|
| Work 28 unit/regression + full pytest suite | SUCCESS |
| Execution Host lifecycle — Linux | SUCCESS |
| Execution Host lifecycle — Windows | SUCCESS |
| Immutable exact-SHA source artifact build/extract/retest | SUCCESS |
| Automatic E2E gate report | SUCCESS |

Full pytest suite: **491 passed, 238 subtests passed**. Both new fsync-failure recovery tests reported \`ok\`.

Extracted immutable source artifact independently retested with unittest discovery: **409 tests, OK**.

Artifacts:
- Source artifact: \`work28-source-artifact-b253d8611ffaeead1fd146ad133544fc29998e28\`, SHA-256 \`2576aed74b8f2f37f0982457c098b33f94a38c20366a8658aede2f63b5bb5b51\`.
- Auto E2E report: \`work28-auto-e2e-report-49200338070\`, SHA-256 \`5c391aa19c1ab8540b76e9c3ff20504255fdfba719749172f95b7d32953e12e5\`.

## 4. Gate and limits

This closes the identified “leaf absent but unlink fsync failed” recovery gap for the tested ABORT/FINALIZE paths. It does not prove hardware power-loss behavior, all filesystem failure modes, adversarial ACL/rename races, native Windows upload filesystem behavior, live Core authorization or deployed MCP 8030 wiring.

Automatic E2E remains:
- Deployed MCP 8030 → Core → Runtime: **BLOCKED**
- Execution Gate: **CLOSED**
- Release: **NOT RELEASED**

F02 remains **PARTIAL / NOT VERIFIED** pending broader BEGIN recovery/fault injection, storage/power-loss tests, lock contention/adversarial races and independent review. F01/F03/F04 remain blocked. PR #108 remains Draft/review-only and unmerged.
