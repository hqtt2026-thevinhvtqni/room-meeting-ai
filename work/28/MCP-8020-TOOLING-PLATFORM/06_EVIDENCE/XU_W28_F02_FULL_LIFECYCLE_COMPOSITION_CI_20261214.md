# Work 28 — F02 full candidate lifecycle-handler composition CI evidence

**Evidence ID:** XU-W28-F02-FULL-LIFECYCLE-COMPOSITION-CI-20261214-001  
**Date:** 2026-12-14 (GMT+07:00)  
**Repository:** hqtt2026-thevinhvtqni/room-meeting-ai  
**Branch:** xu/w28-f02-integration-candidate-20261214  
**PR:** #108 — Draft / review-only; unmerged  
**PR head commit:** beba6c665fee4e4459ac80be692e183a8a10cd45  
**PR base commit:** a07ceae5f702faf20ca7deefb91b2b5477c7a7f7  
**Exact CI merge commit tested:** 21b55743f8d22a646f9bb2c951b817ab09cb4e04  
**Workflow run:** #595 / 49206652044  
**Conclusion:** SUCCESS

## 1. Composition tests

Added `05_TEST/test_sandbox_upload_posix_full_lifecycle_v2.py` to exercise existing candidate handlers together against one temporary POSIX sandbox, a separately provisioned test lock directory, and SQLite Ledger V2.

Three behavioral paths:
1. BEGIN → multiple CHUNK writes → FINALIZE. Verify exact destination bytes, byte count, SHA-256 readback, same-inode publication, staging cleanup, COMPLETED state and quota reconciliation.
2. BEGIN → partial CHUNK → ABORT. Verify exact staging cleanup, ABORTED state and quota reconciliation.
3. BEGIN → incomplete CHUNK ledger → FINALIZE attempt. Reject before publication; keep UPLOADING state/quota and no destination.

The test composes:
- `begin_handle_upload_intent_first_v3`
- `write_chunk_locked_v2`
- `publish_in_work` + `publish_durable`
- `abort_handle_upload_v2`
- `SQLiteUploadLedgerV2`

Test callbacks simulate authorization. They are not a deployed Core authority integration. The destination parent is provisioned in the test fixture before upload; this does not establish production destination mapping/provisioning.

## 2. Exact CI evidence

GitHub Actions run **#595**  
Run ID: `49206652044`  
URL: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/actions/runs/49206652044  
PR head: `beba6c665fee4e4459ac80be692e183a8a10cd45`  
PR base: `a07ceae5f702faf20ca7deefb91b2b5477c7a7f7`  
Exact tested merge commit: `21b55743f8d22a646f9bb2c951b817ab09cb4e04`  
Run conclusion: **SUCCESS**

| Job | Result |
|---|---|
| Work 28 unit/regression + full pytest | SUCCESS |
| Execution Host lifecycle — Linux | SUCCESS |
| Execution Host lifecycle — Windows | SUCCESS |
| Immutable exact-SHA source artifact build/extract/retest | SUCCESS |
| Automatic E2E gate report | SUCCESS |

- Full Work 28 pytest: **508 passed, 238 subtests passed**.
- Unit/regression unittest discovery: **426 tests, OK**.
- Extracted immutable source artifact unittest discovery: **426 tests, OK**.
- Linux lifecycle: SUCCESS.
- Windows lifecycle: SUCCESS.
- Source archive: `work28-source-artifact-21b55743f8d22a646f9bb2c951b817ab09cb4e04`; archive SHA-256: `9880e80931fbab51d66dbb15dcae517c78733ea75e5b993623188d528d6cc15e`.
- Uploaded source artifact ZIP SHA-256: `a810d0c037a457a8de561170540e5f5635b0befe0f9cf948a4006afa523d734a`.
- Auto E2E report artifact: `work28-auto-e2e-report-49206652044`; uploaded report ZIP SHA-256: `eeabc7810d1d9c55e13b62a49db68f103f3dc1c48fcd81a4441078be3236d9e9`.

For this pull-request event, the workflow fetched, tested and archived the synthetic merge commit `21b557...`, containing PR head `beba6...` and base `a07ce...`.

## 3. Gate interpretation and limits

This establishes composition of the candidate handlers on a temporary POSIX filesystem and SQLite ledger. It does not establish:
- active MCP 8030 service registry/provider wiring or deployed request handling;
- trusted Core-issued upload grants, per-operation revocation checks or one-time FINALIZE permit;
- production Sandbox root ancestry, effective ACLs or separately attested lock-root trust;
- native Windows upload filesystem support;
- power-loss/hardware-cache behavior or complete adversarial filesystem race coverage;
- Grok ↔ Manus binary transfer through one deployed MCP instance with byte-count/SHA-256 parity.

Automatic E2E report: CI preconditions PASS; deployed MCP 8030 → Core → Runtime E2E **BLOCKED**; Execution Gate **CLOSED**; Release **NOT RELEASED**.

**Status:** F02 CANDIDATE HANDLER COMPOSITION CI PASS FOR TESTED TEMPORARY POSIX/SQLITE SCOPE ONLY. F02 remains **PARTIAL / NOT VERIFIED**. F01, F03 and F04 remain BLOCKED. PR #108 remains Draft/unmerged; do not treat this evidence as release acceptance.
