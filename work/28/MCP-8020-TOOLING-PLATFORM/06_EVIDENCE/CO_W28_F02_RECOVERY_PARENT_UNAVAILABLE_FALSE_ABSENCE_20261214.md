# Work 28 F02 — Recovery parent-unavailable false-absence finding

Date: 2026-12-14 (GMT+07:00)
Owner: Co — End-to-end Technical Delivery Owner / Lead Implementer
Status: STATIC SOURCE READBACK ONLY / NO PATCH / NO TEST EXECUTION
Severity: HIGH — OPEN

## Sources read
- `04_CODE/sandbox_upload_handle_begin_intent_recovery_v3_candidate.py`
- `04_CODE/sandbox_upload_posix_adapter_v1.py`
- `03_ARCHITECTURE/KA_W28_F02_BEGIN_INTENT_ORPHAN_RECONCILIATION_CONTRACT_20261208.md`

## Finding
In `recover_prepared_begin_intent_v3`, the recovery routine opens the adapter Work handle and then the `.upload-staging` parent. The code has an inner `except FileNotFoundError` around the parent lookup and an outer `except FileNotFoundError` around the adapter Work lookup. Both set `actual = None`.

The routine then reaches `ledger.abort_begin_intent(...)`. When the recorded identity is `(None, None)`, the reason is `RECOVERED_STAGING_ABSENT`; when an identity was recorded, it can still use `RECOVERED_STAGING_CLEANUP_VERIFIED` even though the parent/Work could not be opened.

This conflates at least three materially different states:
1. The expected staging parent was successfully opened and the specific leaf was confirmed absent.
2. The staging parent itself does not exist or cannot be opened.
3. The Sandbox Work root cannot be opened/resolved.

Only case 1 proves the expected staging leaf is absent within the validated namespace. Cases 2 and 3 are inability to inspect, not proof of absence. A missing/unavailable namespace may indicate provisioning drift, mapping error, transient filesystem failure, or an integrity incident. Releasing quota and terminalizing the intent in those states can discard the durable recovery record without proving that no staging object remains in the authoritative namespace.

The F02 contract requires that if the ledger/filesystem relationship is ambiguous or the filesystem identity cannot be established, recovery retain the object and reservation and fail closed. The current broad catches violate that distinction at source level.

## Required correction
- Catch `FileNotFoundError` only around the leaf-level `os.stat(leaf, dir_fd=parent_fd, follow_symlinks=False)` operation, where the parent FD has already been successfully opened and validated.
- Do not convert `adapter.work(...)` or `work.parent(...)` failures into `actual = None`.
- If Work root or staging parent cannot be opened, propagate a typed recovery-blocked error; leave intent PREPARED and reservation unchanged.
- Permit `abort_begin_intent` for absence only after the trusted parent FD is open and the exact expected leaf lookup returns ENOENT.
- Distinguish recovery outcomes in audit: `LEAF_CONFIRMED_ABSENT`, `PARENT_UNAVAILABLE`, `WORK_UNAVAILABLE`, `IDENTITY_MISMATCH`, and `IDENTITY_CLEANUP_DURABLE`. Only the first and last may proceed to terminal resolution, subject to fresh Core authorization and atomic ledger checks.
- Preserve the stable idempotency lock ordering and fresh Core `recover_begin` authorization before filesystem access.

## Required executable tests
1. Work root open raises FileNotFoundError: PREPARED and quota unchanged; no abort.
2. Staging parent open raises FileNotFoundError: PREPARED and quota unchanged; no abort.
3. Parent opens and leaf stat returns ENOENT: exactly one abort/quota release.
4. Parent opens but leaf stat raises PermissionError or I/O error: PREPARED and quota unchanged.
5. Recorded identity exists but parent is unavailable: no false `CLEANUP_VERIFIED` transition.
6. Retry after parent becomes available: recovery re-evaluates leaf under the same idempotency lock and is idempotent.
7. Verify Core denial causes no Work/parent/leaf filesystem operation.

These tests must execute with injected filesystem and ledger behavior. Static source assertions are not acceptance evidence.

## Disposition
F02 remains PARTIAL / NOT VERIFIED. This finding is not patched and no test has run. F01 remains BLOCKED; F03/F04 remain BLOCKED; W10 remains NOT CONNECTED / NOT EXECUTED; Execution Gate remains CLOSED. No upload, cleanup, root provisioning, or production activation was attempted.

**Signed:** Co — End-to-end Technical Delivery Owner / Lead Implementer
