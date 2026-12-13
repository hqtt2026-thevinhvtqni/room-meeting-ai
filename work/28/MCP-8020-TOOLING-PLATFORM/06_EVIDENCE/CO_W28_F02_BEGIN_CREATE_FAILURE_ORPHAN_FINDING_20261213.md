# W28 F02 — BEGIN create failure / orphan staging finding
Date: 2026-12-13 (Asia/Ho_Chi_Minh)
Owner: Co — End-to-end Technical Delivery Owner / Lead Implementer
Severity: HIGH — durable orphan / recovery-state loss
Status: SOURCE-READBACK FINDING / NOT PATCHED / NOT EXECUTED

## 1. Finding

The current Sandbox candidate flow can terminalize a PREPARED BEGIN intent when exclusive staging creation may have succeeded but the helper did not receive a trusted staging identity.

### Evidence chain

1. `sandbox_upload_fs_backend_posix_v1.py`, `PosixHandleBackend.create_exclusive()`:
   - calls `os.open(... O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW ...)`, which creates the directory entry;
   - then calls `_verify_regular(fd)`;
   - if verification raises, the exception handler closes the file descriptor and re-raises, but does not remove the just-created directory entry or return its identity.

2. `sandbox_upload_handle_begin_v2_intent_first_candidate.py`:
   - `created_identity` is initialized to `None`;
   - assignment occurs only after `work.create_exclusive(...)` returns successfully;
   - the outer exception handler re-reads the session and PREPARED intent;
   - when no committed session exists and the intent is PREPARED, the `created_identity is None` branch calls `ledger.abort_begin_intent(...)` directly without inspecting the staging leaf.

3. `sandbox_upload_handle_begin_intent_recovery_v3_candidate.py`:
   - is designed to quarantine an existing staging entry when the PREPARED intent has no trusted inode;
   - it cannot recover that entry if BEGIN has already changed the intent to ABORTED.

## 2. Impact

A create-then-verify failure can leave an unbound `.upload-staging/<upload_id>.part` object while releasing the PREPARED intent/quota reservation and removing the intent from the recovery path. The orphan is not automatically deleted, which is safer than unsafe deletion, but it becomes an untracked object and violates the intended BEGIN crash/failure reconciliation model.

This is not evidence of an outside-root escape. It is a durable lifecycle/accounting/recovery defect. Severity is HIGH because it can leave persistent storage residue and an inconsistent relationship between ledger lifecycle and filesystem state.

## 3. Required remediation

Fail closed and preserve recoverability:

- In the BEGIN outer exception handler, when `created_identity is None`, **do not call `abort_begin_intent`**.
- Leave the intent in PREPARED so the dedicated recovery routine can inspect the deterministic, persisted staging locator.
- Recovery must:
  - acquire the same stable idempotency lock;
  - obtain fresh Core `recover_begin` authorization before filesystem access;
  - inspect the staging leaf relative to retained Work/staging handles;
  - if absent, abort the PREPARED reservation after recording the verified-absent outcome;
  - if present but no trusted device/inode was recorded, quarantine and retain the PREPARED intent for operator review; never unlink by filename;
  - if a trusted identity was recorded, unlink only the exact matching inode and flush the staging parent before aborting the intent.
- The exception path must return/raise a result that clearly states recovery is required; it must not imply the upload was cleaned up.

Do not solve this by unconditional pathname deletion or by marking the intent ABORTED.

## 4. Required regression tests

1. Inject failure in `_verify_regular` after the exclusive `os.open` succeeds; assert the staging entry exists, BEGIN leaves intent PREPARED, and no quota is released.
2. Run authorized recovery with that unbound staging entry; assert quarantine is required and no unlink occurs.
3. Inject failure before `os.open` creates an entry; authorized recovery sees absence and aborts PREPARED intent with one exact quota release.
4. Inject failure after identity recording but before session commit; recovery removes only the recorded inode and flushes the parent before abort.
5. Verify no Core authorization or recovery authorization means zero filesystem inspection/mutation.
6. Verify retry of the same idempotency key cannot create a second staging file while PREPARED remains.
7. Verify audit rows and quota totals remain consistent after each case.

These tests must include executable filesystem fault injection, not only static source-string assertions.

## 5. F02 API compatibility delta

The current Sandbox candidates also show that the V2 lifecycle bridge now calls methods that exist on `SQLiteUploadLedgerV2`:
- finalize: `get`, `transition_nonterminal`, `record_published_identity`, `complete_upload`;
- abort: `get`, `transition_nonterminal`, `abort_upload`;
- recovery: `get`, `record_published_identity`, `complete_upload`, `abort_upload`;
- BEGIN: `by_key`, `get_intent_by_key`, `reserve_begin_intent`, `record_begin_staging_identity`, `commit_begin_intent`, `abort_begin_intent`;
- CHUNK: `get_chunk`, `accept_chunk`.

Therefore the earlier generic concern about legacy `ledger.transition/db/audit` calls must be scoped to older helpers, not attributed to the current V2 bridge without checking the exact module. This source-level API-name match does **not** prove semantic compatibility, integration, runtime wiring or execution.

## 6. Evidence limits and disposition

This finding is based on Sandbox source readback. No source file was modified, no exact candidate bytes were executed, and no Python compile, pytest, filesystem fault injection, crash test, quota reconciliation, Core call, MCP tools/list, Windows test or independent QA was performed.

- F02 BEGIN create-failure recovery: **HIGH FINDING / OPEN**.
- V2 store-to-bridge API names: **SOURCE-LEVEL MATCH OBSERVED / SEMANTICS NOT EXECUTED**.
- F02 overall: **PARTIAL / NOT VERIFIED**.
- F01 remains BLOCKED; F03/F04 remain BLOCKED.
- Work28 remains ACTIVE / INTEGRATION BLOCKED / NOT RELEASED; Execution Gate CLOSED.

**Signed:** Co — End-to-end Technical Delivery Owner / Lead Implementer
