# Work 28 — F02 intent-first BEGIN live integration evidence

**Evidence ID:** XU-W28-F02-BEGIN-INTENT-FIRST-CI-20261214-001  
**Date:** 2026-12-14  
**Repository:** hqtt2026-thevinhvtqni/room-meeting-ai  
**Branch:** xu/w28-f02-integration-candidate-20261214  
**Tested commit:** 675bead62a775460ea27b310a2e4aeb6da3015d7  
**PR:** #108 — Draft / review-only

## 1. Tests added

Extended \`05_TEST/test_sandbox_upload_posix_begin_recovery_v4.py\` to exercise the actual intent-first BEGIN v3 handler against the POSIX adapter and SQLite Ledger V2:

1. Normal BEGIN creates the empty staging placeholder, commits exactly one UPLOADING session, and leaves quota consistent. The placeholder is empty by design; CHUNK owns byte writes.
2. Idempotent retry returns the same upload ID/session and does not create a duplicate staging file.
3. Injected failure after staging creation but before identity binding leaves the PREPARED intent and unbound staging object. Recovery v4 quarantines the object rather than deleting it or releasing quota.

The existing five PREPARED BEGIN v4 recovery tests also remain green, including durable-absence fsync failure/retry and fresh authorization before Work open.

## 2. Exact-SHA CI result

GitHub Actions workflow run **#588**  
Run ID: \`49202042716\`  
URL: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/actions/runs/49202042716  
Head SHA: \`675bead62a775460ea27b310a2e4aeb6da3015d7\`  
Conclusion: **SUCCESS**

| Job | Result |
|---|---|
| Work 28 unit/regression + full pytest suite | SUCCESS |
| Execution Host lifecycle — Linux | SUCCESS |
| Execution Host lifecycle — Windows | SUCCESS |
| Immutable exact-SHA source artifact build/extract/retest | SUCCESS |
| Automatic E2E gate report | SUCCESS |

Full pytest suite: **500 passed, 238 subtests passed**. The three new intent-first BEGIN tests and five BEGIN v4 recovery tests report \`ok\`.

Extracted immutable source artifact independently retested with unittest discovery: **418 tests, OK**.

Artifacts:
- Source artifact: \`work28-source-artifact-59c7b88d34a0f0fa29469f0a709d2bfb7d512299\`, SHA-256 \`9e9eca1dc6c384baefc615541eea5f8a56eae562be44b3fe13bb322db58b373f\`.
- Auto E2E report: \`work28-auto-e2e-report-49202042716\`, SHA-256 \`bc23c8de5d8b0195d4708ae1c58639fb9b99048e5dcf9df8e541cf68ceb0fc10\`.

## 3. Gate and limitations

This verifies the isolated intent-first BEGIN v3 handler and PREPARED recovery v4 against a temporary POSIX sandbox and SQLite ledger. It does not prove production service wiring, deployed Core authority, production root/ACL trust, native Windows upload filesystem, power-loss/hardware-cache behavior, or deployed MCP 8030 E2E.

Automatic E2E remains:
- Deployed MCP 8030 → Core → Runtime: **BLOCKED**
- Execution Gate: **CLOSED**
- Release: **NOT RELEASED**

F02 remains **PARTIAL / NOT VERIFIED** pending full CHUNK + BEGIN/FINALIZE/ABORT service composition, wider filesystem/power-loss fault coverage, adversarial lock-root/ancestor races and independent review. F01/F03/F04 remain blocked. PR #108 remains Draft/review-only and unmerged.
