# CO — W28 F02 BEGIN v3 Recovery-Safe Candidate Delta
Date: 2026-12-14
Status: SANDBOX READBACK VERIFIED / NOT COMPILED / NOT TESTED / NOT SERVICE-WIRED

## Source trace
Read directly from Work28 Sandbox:
- 04_CODE/sandbox_upload_handle_begin_v2_intent_first_candidate.py
- 04_CODE/sandbox_upload_handle_begin_intent_recovery_v3_candidate.py
- 04_CODE/sandbox_upload_fs_backend_posix_v1.py
- 04_CODE/sandbox_upload_posix_adapter_v1.py
- 04_CODE/sandbox_upload_ledger_v2_store_candidate.py

Confirmed failure sequence:
1. POSIX create_exclusive performs os.open(O_CREAT|O_EXCL|O_NOFOLLOW), creating the leaf.
2. It then calls _verify_regular(fd).
3. If post-create verification raises, create_exclusive closes fd and re-raises without returning identity.
4. BEGIN's created_identity remains None.
5. v2 outer exception handler interprets created_identity is None as BEGIN_FAILED_BEFORE_FILE_CREATE and aborts PREPARED intent, releasing quota although a leaf may exist.
6. The same outer handler catches FileNotFoundError from Work-root and parent-open cleanup and treats it as already absent before aborting, duplicating the false-absence class.

## Candidate created
04_CODE/sandbox_upload_handle_begin_v3_recovery_safe_candidate.py

Changes relative to v2 candidate:
- Keeps intent-first reservation.
- Removes local identity cleanup and ledger abort from exception handlers.
- Never infers no-create from created_identity=None.
- On any failure with durable PREPARED intent and no committed session, preserves PREPARED + quota and re-raises. Dedicated recovery must obtain fresh recover_begin authorization and inspect filesystem state.
- If an ambiguous commit readback finds a matching committed session, returns that durable session; conflicting identity/state fails closed.
- No filename-only cleanup and no automatic quota release from BEGIN exception handling.

This makes the post-create verification failure safe in the sense that an unbound entry remains quarantined under PREPARED reservation rather than being orphaned after an ABORTED ledger transition. It does not automatically delete or adopt an unbound object.

## Recovery v4 dependency
04_CODE/sandbox_upload_handle_begin_intent_recovery_v4_candidate.py now ensures the fixed .upload-staging parent under an already validated Work handle (create=True; ensure_child_dir fsyncs the parent when newly created) before checking the exact leaf. Only leaf-level ENOENT after that parent FD is open proves absence. Work-root failure remains WORK_UNAVAILABLE; inability to establish/open parent remains blocked; unbound object remains quarantine-required.
This parent-creation behavior itself requires F01-approved root trust and executable tests.

## Important limitations
- Candidate source only; not canonical implementation and not wired into any service.
- No Python compile, pytest, fault injection, crash/restart, multiprocess, race or Windows test executed.
- No runtime runner is exposed by the available Work28 Sandbox tools.
- The low-level create_exclusive still closes its descriptor on post-create verification failure; v3 deliberately preserves PREPARED and recovery v4 quarantines the unbound object. A future enhancement may return a typed exception carrying a verified created identity, but it must not weaken the quarantine rule.
- Adapter unlink_regular remains dependent on F01 namespace protection against concurrent untrusted mutation.
- Ledger abort_begin_intent itself uses one transaction for PREPARED->ABORTED, quota decrement and audit; this source-level transaction was read, not executed.
- F01/F03/F04 gates remain blocked; Windows upload remains disabled.

## Required tests before adoption
1. Failure before Work open: PREPARED/quota retained; authorized recovery can establish staging parent and confirm leaf absent.
2. Failure before parent creation: same.
3. create_exclusive creates entry then _verify_regular fails: PREPARED/quota retained; recovery reports quarantine-required; no unlink.
4. create_exclusive fails before creating entry: PREPARED/quota retained; recovery confirms exact leaf absent then aborts once.
5. file flush or parent fsync failure after create: PREPARED/quota retained; recovery exact-identity or quarantine path.
6. identity recorded, commit fails before transaction: exact cleanup + durable parent flush before abort.
7. commit succeeded but caller receives exception: readback returns committed session; no cleanup.
8. Work unavailable / parent permission or I/O failure: no abort and no quota release.
9. Core recovery denial: no filesystem calls.
10. Concurrent retry/recovery: one idempotency lock, no duplicate session or quota release.
11. Crash after cleanup flush before ledger abort: retry observes exact leaf absence and terminalizes once.
12. Audit/quota row-count mismatch: transaction rolls back.

## Disposition
This is a conservative candidate remediation, not implementation PASS. F02 remains PARTIAL / NOT VERIFIED pending independent review and executed tests. Work28 remains ACTIVE / INTEGRATION BLOCKED / NOT RELEASED; Execution Gate CLOSED.
