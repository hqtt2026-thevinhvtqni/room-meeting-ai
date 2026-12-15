# Work 28 — F02 CHUNK lifecycle v2 behavioral CI evidence

**Evidence ID:** XU-W28-F02-CHUNK-LIFECYCLE-V2-CI-20261214-001  
**Date:** 2026-12-14 (GMT+07:00)  
**Repository:** hqtt2026-thevinhvtqni/room-meeting-ai  
**Branch:** xu/w28-f02-integration-candidate-20261214  
**PR:** #108 — Draft / review-only; unmerged  
**PR head commit:** 8047a0c8c5926e10ae5b57000479b8f2bf50131c  
**PR base commit:** a07ceae5f702faf20ca7deefb91b2b5477c7a7f7  
**Exact CI merge commit tested:** 3c541f3e2df818327d82fab65c0773059fd4914b  
**Workflow run:** #592 / 49206302712  
**Conclusion:** SUCCESS

## 1. Behavioral test addition

Added `05_TEST/test_sandbox_upload_posix_chunk_lifecycle_v2.py` (commit `8047a0c8c5926e10ae5b57000479b8f2bf50131c`) to exercise `write_chunk_locked_v2` against a temporary owner-controlled POSIX sandbox, a separately provisioned test lock directory, and SQLite Ledger V2.

Five behavioral cases:
1. Accept contiguous chunks with a shorter final chunk; verify offsets, lengths, staging bytes, ledger cursor and quota reconciliation.
2. Accept an identical replay only after readback verification; reject out-of-order, wrong-length and over-limit chunks without mutation.
3. Reject replay with a different payload and reject replay when already committed staging bytes have been altered.
4. Inject Ledger commit failure after file write/flush; verify the cursor remains unchanged and retry truncates the uncommitted tail before accepting the same chunk.
5. Verify fresh authorization denial occurs before opening the Work filesystem.

The tests exercise the existing V2 chunk handler; no deployed Core integration or active MCP service wiring was added.

## 2. Exact CI evidence

GitHub Actions run **#592**  
Run ID: `49206302712`  
URL: https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/actions/runs/49206302712  
PR head: `8047a0c8c5926e10ae5b57000479b8f2bf50131c`  
PR base: `a07ceae5f702faf20ca7deefb91b2b5477c7a7f7`  
Tested merge commit: `3c541f3e2df818327d82fab65c0773059fd4914b`  
Run conclusion: **SUCCESS**

| Job | Result |
|---|---|
| Work 28 unit/regression + full pytest | SUCCESS |
| Execution Host lifecycle — Linux | SUCCESS |
| Execution Host lifecycle — Windows | SUCCESS |
| Immutable exact-SHA source artifact build/extract/retest | SUCCESS |
| Automatic E2E gate report | SUCCESS |

- Full Work 28 pytest: **505 passed, 238 subtests passed**.
- Unit/regression unittest discovery: **423 tests, OK**.
- Extracted immutable artifact unittest discovery: **423 tests, OK**.
- New CHUNK behavioral tests are included in the exact tested merge commit and full suite.
- Source archive: `work28-source-artifact-3c541f3e2df818327d82fab65c0773059fd4914b`; archive SHA-256: `ebf66b15154f247f8fdd074c186efd51749035ce124b4640967e0ab2309c9077`.
- Uploaded source artifact ZIP SHA-256: `3cc77a9f3823ed27141c46b764aeeaa3ff41d330fc3b0daf8e5b5a126ee5217b`.
- Auto E2E report artifact: `work28-auto-e2e-report-49206302712`; uploaded report ZIP SHA-256: `cfedec4e64de1b30e4c02bc24fd06a44157e22b6ce083375569c3980874616d7`.

For PR events, `github.sha` is the synthetic merge commit. The workflow fetched, tested and archived that exact merge commit, which contains the stated PR head and base. The PR head SHA is recorded separately above to avoid conflating the two.

## 3. Gate interpretation and limits

The CI run proves only the tested source/test behavior on the runner. The CHUNK tests use a temporary POSIX filesystem and SQLite ledger. They do not prove:
- the complete deployed BEGIN → CHUNK → FINALIZE → ABORT service composition;
- production Sandbox root ancestry, effective ACLs or lock-root provisioning;
- power-loss/hardware-cache behavior or the full adversarial filesystem race matrix;
- native Windows upload filesystem support;
- deployed Core upload capability/revocation authorization;
- MCP 8030 registration, provider wiring, process identity or binary transport;
- Grok ↔ Manus E2E byte-count/SHA-256 parity.

Automatic E2E report remains: CI preconditions PASS; deployed MCP 8030 → Core → Runtime E2E **BLOCKED**; Execution Gate **CLOSED**; Release **NOT RELEASED**.

**Status:** CHUNK V2 BEHAVIORAL CI PASS FOR TESTED TEMPORARY POSIX/SQLITE SCOPE ONLY. F02 remains **PARTIAL / NOT VERIFIED**. F01, F03 and F04 remain BLOCKED. PR #108 remains Draft and must not be merged as a complete upload implementation.
