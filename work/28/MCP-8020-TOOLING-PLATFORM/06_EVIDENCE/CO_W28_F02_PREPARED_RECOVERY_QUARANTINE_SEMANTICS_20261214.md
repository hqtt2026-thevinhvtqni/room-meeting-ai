# Work 28 F02 — PREPARED recovery quarantine behavior and BEGIN reservation semantics

Date: 2026-12-14 (GMT+07:00)
Owner: Co — End-to-end Technical Delivery Owner / Lead Implementer
Status: STATIC SOURCE READBACK ONLY / NO PATCH / NO TEST EXECUTION

## Sources read

- `04_CODE/sandbox_upload_handle_begin_v2_intent_first_candidate.py`
- `04_CODE/sandbox_upload_handle_begin_intent_recovery_v3_candidate.py`
- `04_CODE/sandbox_upload_ledger_v2_store_candidate.py`
- `04_CODE/sandbox_upload_posix_adapter_v1.py`
- `05_TEST/test_sandbox_upload_handle_begin_intent_recovery_v3_contract.py`

## 1. Correction: PREPARED recovery does not perform quarantine

The v3 recovery module docstring says an unbound staging entry “is quarantined”. Actual behavior at the reviewed lines is:
- `_entry_identity()` returns a device/inode pair only for a regular file; non-regular entries raise.
- When an entry exists but the PREPARED intent has `(staging_device, staging_inode) == (None, None)`, recovery raises `PreparedBeginQuarantineRequired`.
- There is no quarantine directory, rename/move operation, quarantine ledger transition, quarantine receipt, or recovery continuation in this module.

Therefore this is a fail-closed quarantine-required signal, not an implemented quarantine. The module's docstring and any report that implies actual quarantine are overstated and must be corrected. The file remains at its staging locator, the intent remains PREPARED, and the reservation remains held. This behavior avoids unsafe deletion but leaves an operator/recovery work item unresolved.

A real quarantine implementation must be separately specified and tested. At minimum it needs: a dedicated service-owned quarantine namespace; retained F01-approved directory handles; no-replace movement (never overwrite); validation that the source entry is the expected object type; durable flush of source and quarantine parent directories; post-move identity/readback; a durable ledger/audit state recording quarantine outcome; idempotent retry and collision behavior; and fresh operation-scoped Core authorization before filesystem access. If F01 cannot prove namespace integrity, do not attempt a rename based on an untrusted name; remain fail-closed and retain PREPARED.

## 2. BEGIN unknown-identity branch: safest correction and quota consequence

The intent-first BEGIN candidate initializes `created_identity = None` and only assigns it after `work.create_exclusive()` returns. The POSIX backend creates the directory entry before verifying the opened FD. If verification fails after creation, the caller cannot distinguish “no file created” from “file created but identity not returned”.

The current outer exception branch aborts the PREPARED intent whenever `created_identity is None`. That is unsafe because it can release quota and mark ABORTED while an unbound staging entry remains.

Required fail-closed correction:
- Do not call `abort_begin_intent` from the BEGIN exception handler when identity is unknown.
- Leave the durable intent PREPARED and surface the original error plus a recovery-required outcome.
- Recovery obtains fresh Core authorization before filesystem access and checks the deterministic locator under the same idempotency lock.
- If the entry is absent, recovery may abort the PREPARED intent and release quota atomically.
- If an entry exists but identity is unknown, do not unlink it. Quarantine only through the separately approved mechanism; otherwise retain PREPARED and raise a clear operator-action-required state.
- If a recorded identity exists, unlink only that exact identity through the F01-approved adapter, flush the parent, then abort the intent.

Consequence: even failures that happened before the file-create syscall may leave a PREPARED intent and reservation until recovery confirms the entry is absent. This temporarily retains quota but avoids guessing whether a file was created. Recovery scheduling/monitoring and bounded reservation expiry are required; expiry must not silently release quota while a staging object may remain.

## 3. Ledger transaction observations

The inspected V2 store:
- Reserves quota and inserts/reuses the PREPARED intent transactionally.
- Records staging device/inode only while intent remains PREPARED.
- Requires recorded identity to be present and equal before committing the session.
- Aborts the PREPARED intent and decrements reserved bytes/active uploads in one transaction.

This supports the intended ledger atomicity at source level. It does not compensate for the filesystem side effect occurring before the identity has been durably recorded. Nor does it prove SQLite durability settings, crash semantics, service integration, or behavioral correctness; no store tests were executed in this session.

## 4. Test gaps to close

The existing v3 recovery contract test checks source strings and source order. It does not exercise:
1. unbound regular file remains untouched and PREPARED/quota remain reserved;
2. non-regular/symlink locator fails closed without following it;
3. successful quarantine, no-replace collision, crash before/after rename, parent fsync and identity readback;
4. repeated recovery after quarantine is idempotent;
5. absent entry causes exactly one quota release and audit transition;
6. recorded identity mismatch/replacement never deletes the replacement;
7. recovery authorization denial performs no filesystem operation;
8. create-then-verify failure preserves PREPARED and does not release quota;
9. pre-create failure remains recoverable and releases quota only after absence is verified;
10. concurrent retry/recovery serializes on the same idempotency lock.

These must be executable tests with injected filesystem/ledger failures, not static assertions.

## 5. Gate decision

F02 remains PARTIAL / NOT VERIFIED. The orphan path is open; actual quarantine is not implemented in the reviewed v3 candidate; no fault-injection tests or runtime recovery have been executed. F01 remains BLOCKED, so no filesystem quarantine or production cleanup action is authorized. F03/F04 remain BLOCKED. Execution Gate remains CLOSED.

**Signed:** Co — End-to-end Technical Delivery Owner / Lead Implementer