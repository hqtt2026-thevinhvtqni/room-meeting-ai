# Work 28 — F02 PREPARED BEGIN recovery v4 evidence

**Evidence ID:** XU-W28-F02-BEGIN-RECOVERY-V4-CI-20261214-001  
**Date:** 2026-12-14  
**Repository:** hqtt2026-thevinhvtqni/room-meeting-ai  
**Branch:** xu/w28-f02-integration-candidate-20261214  
**Tested commit:** a8c1e7e663f1dd5c6c0191eaa672bb29f958e290  
**PR:** #108 — Draft / review-only

## 1. Remediation

PREPARED BEGIN recovery v4 previously flushed the staging parent only when it removed a recorded staging inode. It did not flush when the exact staging leaf was already absent. This left the same durable-absence gap found in FINALIZE and ABORT.

Updated \`recover_prepared_begin_intent_v4\` to flush the validated staging parent after exact leaf inspection in both branches:
- matching recorded inode: remove exact inode, then flush parent;
- exact leaf absent: flush parent before aborting the PREPARED intent and releasing quota.

Any parent flush failure is mapped to \`PreparedBeginIoBlocked\`; the PREPARED intent and quota reservation remain intact.

## 2. Behavioral POSIX + SQLite tests

Added \`05_TEST/test_sandbox_upload_posix_begin_recovery_v4.py\` with five tests:

1. Missing exact leaf: parent is opened/created, flushed, then PREPARED intent is aborted and quota released.
2. Matching recorded staging inode: exact file is removed and intent aborts.
3. Unbound staging object: quarantine required; file is retained and quota remains reserved.
4. Authorization denial: no Work filesystem open occurs before fresh Core recovery authorization.
5. Injected staging-parent fsync failure after unlink: first recovery leaves PREPARED/quota reserved; second recovery must fsync the same parent inode before ABORTED/quota release.

All five tests passed on the exact tested SHA.

## 3. Exact-SHA CI result

GitHub Actions workflow run **#582**  
Run ID: \`49201445220\`  
URL: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/actions/runs/49201445220  
Head SHA: \`a8c1e7e663f1dd5c6c0191eaa672bb29f958e290\`  
Conclusion: **SUCCESS**

| Job | Result |
|---|---|
| Work 28 unit/regression + full pytest suite | SUCCESS |
| Execution Host lifecycle — Linux | SUCCESS |
| Execution Host lifecycle — Windows | SUCCESS |
| Immutable exact-SHA source artifact build/extract/retest | SUCCESS |
| Automatic E2E gate report | SUCCESS |

Full pytest suite: **497 passed, 238 subtests passed**. The five BEGIN v4 tests report \`ok\`.

Extracted immutable source artifact independently retested with unittest discovery: **415 tests, OK**.

Artifacts:
- Source artifact: \`work28-source-artifact-4cfc24a89dc53621ef03195bc9e894fa774fe099\`, SHA-256 \`9aeb4cf0df8a287102d10404be65a98757af5f84895f51dcf49a51108dac9db1\`.
- Auto E2E report: \`work28-auto-e2e-report-49201445220\`, SHA-256 \`a3628c72f97deb8ee67ea8c1049b2af368527556663217dd961d5086a3c43a65\`.

## 4. Gate and limitations

This proves the isolated PREPARED BEGIN v4 recovery candidate under a temporary POSIX root and SQLite ledger for the five tested cases. It does not prove service wiring, production root ancestry/ACL trust, power-loss behavior, all filesystem fault modes, native Windows upload filesystem, live Core authorization, or deployed MCP 8030 E2E.

Automatic E2E remains:
- Deployed MCP 8030 → Core → Runtime: **BLOCKED**
- Execution Gate: **CLOSED**
- Release: **NOT RELEASED**

F02 remains **PARTIAL / NOT VERIFIED** pending full BEGIN operation/recovery integration, broader filesystem/power-loss fault injection, lock-root replacement/adversarial races and independent review. F01/F03/F04 remain blocked. PR #108 remains Draft/review-only and unmerged.
