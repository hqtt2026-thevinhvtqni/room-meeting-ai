# Work 28 F02 lifecycle delta audit — CHUNK / ABORT / FINALIZE / durable publish

**Date:** 2026-12-14  
**Owner:** Co  
**Scope:** Static source/readback audit of isolated Sandbox candidates only.  
**Status:** FINDINGS RECORDED — NOT PATCHED / NOT EXECUTED / NOT INTEGRATED.

## Files inspected
- `04_CODE/sandbox_upload_handle_chunk_lifecycle_v1.py`
- `04_CODE/sandbox_upload_handle_chunk_lifecycle_v2_store_candidate.py`
- `04_CODE/sandbox_upload_handle_abort_recovery_v1.py`
- `04_CODE/sandbox_upload_handle_abort_recovery_v2_store_candidate.py`
- `04_CODE/sandbox_upload_durable_publish_v1.py`
- `04_CODE/sandbox_upload_durable_publish_adapter_v1.py`
- `04_CODE/sandbox_upload_ledger_v2_lifecycle_bridge_candidate.py`
- `04_CODE/sandbox_upload_ledger_v2_store_candidate.py`
- BEGIN v3 and PREPARED recovery v4 candidates, for cross-lifecycle consistency.

## Findings

### F02-HIGH-CHUNK-01 — CHUNK is conservative but requires executed crash/replay tests
The V2 chunk candidate validates byte/index geometry, takes the shared per-upload lock, obtains a fresh authorized UPLOADING row, verifies the staging inode, flushes chunk bytes before committing the ledger cursor, and checks replay bytes against the durable chunk row. A crash after file flush but before ledger commit can leave an uncommitted tail; the next write truncates only the tail beyond the committed cursor and flushes before retrying.

This is a plausible recovery protocol, not proof. It depends on every lifecycle operation using the same lock-root and lock identity, F01 namespace trust, and the ledger API's real transaction durability. Required execution: fault injection at write/flush/ledger commit boundaries; identical and conflicting replay; short writes; truncated/extended staging; two-process same-upload contention; verify bytes, chunk rows, cursor, audit and quota after restart.

### F02-HIGH-ABORT-01 — ABORT recovery treats parent-open failure as proof of absence
In `sandbox_upload_handle_abort_recovery_v2_store_candidate.py`, `recover_aborting_handle_upload_v2` catches `FileNotFoundError` around the entire `with work.parent(sp, create=False)` block (lines 90–97). This catches both exact leaf absence and inability to open the staging parent. It then persists ABORTED and releases quota through the ledger bridge.

Only ENOENT from stat of the exact staging leaf under an already-open, validated parent FD can prove leaf absence. Work-root/parent-open failure must leave ABORTING and quota reserved, return a typed blocked outcome, and be retried after fresh Core authorization. Do not convert namespace unavailability into cleanup success.

The older V1 helper has the same pattern in `_entry_identity_at`: it catches FileNotFoundError around parent open and returns None. This is not acceptable evidence that the exact leaf is absent.

### F02-HIGH-FINALIZE-01 — FINALIZE recovery can complete without proving staging cleanup
In the V2 finalization recovery path (lines 151–161), `FileNotFoundError` is caught around the whole staging-parent open/inspection/unlink block. The code then calls `ledger.complete_upload(...)`, which releases quota. If the staging parent cannot be opened, this broad catch can treat the failure as if the staging entry had already been removed. The destination may be verified, but cleanup is not proven.

Required correction: distinguish parent unavailable from exact leaf ENOENT under an opened parent FD. Only exact leaf absence or successful identity-checked unlink followed by parent fsync may satisfy cleanup. Parent unavailable, PermissionError, or I/O failure must retain FINALIZING, published identity and quota. Recovery must be idempotent.

### F02-HIGH-BEGIN-02 — BEGIN v3 references an undefined exception class
In `sandbox_upload_handle_begin_v3_recovery_safe_candidate.py`, the module defines `HandleBeginV3Error` but multiple validation and control-flow branches raise `HandleBeginV2Error` (e.g. lines 28, 59, 62, 69, 74, 77, 87, 90, 95, 98, 109–110, 188). No `HandleBeginV2Error` definition/import exists in this module.

Python may compile the module because the name is resolved at runtime, but any such error branch raises NameError instead of the intended typed exception. Replace all references with the defined V3 exception (or define a deliberate compatibility alias), then add executable tests for every validation/error branch and static undefined-name/lint checking. This is a candidate defect, not a test result.

## Positive source-level observations
- CHUNK V2 commits file data before the ledger cursor and verifies durable replay bytes.
- Ledger V2 `accept_chunk` transaction inserts the chunk row, advances cursor and appends audit in one transaction.
- Ledger V2 `record_published_identity` requires FINALIZING and binds the final device/inode to the original staging inode.
- Ledger V2 `complete_upload` requires the recorded final identity and atomically marks COMPLETED, releases quota and writes audit.
- Durable publish candidate orders FINALIZING intent → no-replace publication → destination directory flush → readback → published identity binding → staging unlink → staging parent flush → COMPLETED.
- These source sequences are not executed evidence and remain dependent on F01 and trusted Core authorization.

## Required remediation and tests
1. Fix undefined exception references in BEGIN v3.
2. In ABORT recovery, catch FileNotFoundError only around exact leaf stat after opening the validated parent FD; parent unavailable remains ABORTING.
3. In FINALIZE recovery, use the same distinction; never complete/release quota without cleanup proof.
4. Add typed outcomes: `LEAF_CONFIRMED_ABSENT`, `PARENT_UNAVAILABLE`, `WORK_UNAVAILABLE`, `IDENTITY_MISMATCH`, `IDENTITY_CLEANUP_DURABLE`, `IO_BLOCKED`.
5. Add executable fault-injection tests for each failure window, retry/idempotency, replay, multiprocess locking, quota/audit consistency and restart recovery.
6. Re-run independent F01 callsite/namespace review; the inode-safe unlink operation still depends on protected directory namespace.
7. Obtain Ka security review and Vi independent QA after executable evidence exists.

## Evidence boundary
- Source inspected through ROOM-HOP Sandbox read-probe only.
- No compile, pytest, SQLite runtime, fault injection, crash/restart, multiprocess race, Core live authorization, MCP tools/list, binary upload, Windows test, GitHub Actions run or deployment performed.
- No PASS is claimed.
- F01 BLOCKED; F02 PARTIAL / NOT VERIFIED; F03 BLOCKED; F04 BLOCKED; W10 NOT CONNECTED / NOT EXECUTED.
- Work 28 remains ACTIVE / INTEGRATION BLOCKED / NOT RELEASED; Execution Gate CLOSED.
