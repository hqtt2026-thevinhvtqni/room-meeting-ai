# CO — W28 F02 Consolidated Remediation Work Package
Date: 2026-12-14
Status: SOURCE FINDINGS CONFIRMED BY READBACK / NO PATCH / NO TEST EXECUTION

## Scope
Work28 Sandbox candidates and contracts read:
- 04_CODE/sandbox_upload_handle_begin_intent_recovery_v3_candidate.py
- 04_CODE/sandbox_upload_ledger_v2_store_candidate.py
- 04_CODE/sandbox_upload_posix_adapter_v1.py
- 03_ARCHITECTURE/KA_W28_F02_BEGIN_INTENT_ORPHAN_RECONCILIATION_CONTRACT_20261208.md
- 03_ARCHITECTURE/KA_W28_F02_ABORT_RECOVERY_CONTRACT_20261208.md
These are isolated candidates/design contracts, not canonical GitHub implementation, service wiring or execution evidence.

## F02-HIGH-01 — BEGIN create-then-verify orphan
POSIX create_exclusive creates a directory entry before post-create verification can fail. If it raises, caller may receive no identity; BEGIN cannot safely identify the object for cleanup. The exception path can abort PREPARED intent while leaving a staging entry.
Required: retain PREPARED + quota when create may have succeeded and identity is not durably recorded; never unlink by filename. Recovery requires fresh Core recover_begin authorization before filesystem access. Open validated Work and staging parent via trusted handles. Exact leaf ENOENT under that opened parent permits terminalization; unbound existing object is quarantined; recorded identity is cleaned only by exact identity + parent fsync, then ledger terminalization/quota release.

## F02-HIGH-02 — parent unavailable falsely treated as leaf absent
In recover_prepared_begin_intent_v3, FileNotFoundError is caught around adapter.work(...), work.parent(...), and leaf inspection. All set actual=None. The function may call abort_begin_intent even though trusted parent was never opened. This confuses inability to inspect with proof of absence and can release quota while staging remains.

Required correction:
- Catch FileNotFoundError as absence only around os.stat(leaf, dir_fd=validated_parent_fd, follow_symlinks=False).
- Work-root open failure => WORK_UNAVAILABLE; staging-parent open failure => PARENT_UNAVAILABLE; both retain PREPARED + quota.
- PermissionError, generic OSError, I/O failure and identity mismatch never normalize to absence.
- Only LEAF_CONFIRMED_ABSENT or IDENTITY_CLEANUP_DURABLE can terminalize, after fresh Core authorization and exact conditional ledger transaction.

Outcome vocabulary: LEAF_CONFIRMED_ABSENT; PARENT_UNAVAILABLE; WORK_UNAVAILABLE; PERMISSION_OR_IO_BLOCKED; IDENTITY_MISMATCH; UNBOUND_OBJECT_QUARANTINE_REQUIRED; IDENTITY_CLEANUP_DURABLE.

## Required recovery protocol
1. Acquire stable idempotency lock shared with BEGIN.
2. Reload PREPARED intent under lock.
3. Fresh Core authorization scoped to recover_begin and exact principal/grant/revocation epoch/upload/Work mapping/intent. Denial precedes all FS calls.
4. Validate persisted logical locator and identity tuple.
5. Open Work root and staging parent through retained handles; failures are typed blocked outcomes with no ledger mutation.
6. Inspect exact leaf relative to validated parent FD. Only leaf-level ENOENT proves absence.
7. Existing object without recorded identity => quarantine; mismatched identity => block; exact recorded identity => identity-bound unlink + parent fsync.
8. One SQLite BEGIN IMMEDIATE transaction conditionally writes terminal audit and releases quota exactly once. Row-count mismatch rolls back.
9. Repeated recovery is idempotent; terminal state cannot double-release quota.

## Executable acceptance tests (not static assertions)
BEGIN failure matrix:
B1 create then post-create verify fails => PREPARED/quota retained, unbound object quarantined.
B2 failure before create => opened parent + exact ENOENT, abort once.
B3 identity recorded then later failure => exact identity cleanup + fsync before release.
B4 Core denial => no filesystem calls, ledger unchanged.
B5 repeated recovery => one terminal audit/release.
B6 replacement/inode mismatch => no unlink, PREPARED retained.
B7 concurrent retry/recovery => shared lock prevents duplicate session/reservation/release.

Parent/Work false-absence matrix:
R1 Work unavailable => WORK_UNAVAILABLE, PREPARED/quota unchanged.
R2 parent unavailable => PARENT_UNAVAILABLE, PREPARED/quota unchanged.
R3 parent opened + leaf ENOENT => terminalize/release once.
R4 PermissionError/generic I/O => blocked, no terminal transition.
R5 recorded identity + parent unavailable => retain PREPARED/quota.
R6 transient failure then retry => resolve only after actual leaf state is established, idempotently.
R7 Core denial => no FS calls, ledger/quota unchanged.

Cross-cutting invariants: exactly one durable owner at every crash point (session, unresolved intent, or terminal intent with no object and released quota); no active session without verified staging identity; no filename-only cleanup; no release on inability to inspect; no auth bypass; audit+quota atomic exactly once.

## Disposition
F02 remains PARTIAL / NOT VERIFIED; both HIGH findings OPEN. No patch, migration, compile, pytest, fault injection, crash/restart test or service wiring performed. This report is a remediation work package, not PASS evidence.
F01 BLOCKED (trusted dedicated content + separate lock root ancestry/ACL proof; Windows native handle backend absent).
F03 BLOCKED / NOT IMPLEMENTED in inspected canonical source; dedicated Core upload authority requires separate design/approval. Execution grants are not upload grants.
F04 BLOCKED / NOT REGISTERED / NOT WIRED; binary handlers must not be exposed before F01–F03 pass.
W10 bounded Windows test client/observer only, not authority/backend; no W10 action executed.
Historical MCP :8020 remains quarantined. No probing, restart, activation or routing.
Overall Work28 ACTIVE / INTEGRATION BLOCKED / NOT RELEASED; Execution Gate CLOSED.
