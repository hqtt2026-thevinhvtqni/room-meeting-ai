# CO — W28 F02 PREPARED-BEGIN Recovery v4 Candidate Delta
Date: 2026-12-14
Status: SANDBOX READBACK VERIFIED / NOT COMPILED / NOT TESTED / NOT SERVICE-WIRED

## Change
Created isolated candidate:
04_CODE/sandbox_upload_handle_begin_intent_recovery_v4_candidate.py

The v4 candidate addresses the v3 false-absence defect by:
- Separating Work context entry from parent context entry with ExitStack.enter_context.
- Mapping FileNotFoundError during Work entry to WORK_UNAVAILABLE.
- Mapping FileNotFoundError during parent entry to PARENT_UNAVAILABLE.
- Catching FileNotFoundError as absence only inside _entry_identity(), specifically around os.stat(leaf, dir_fd=validated_parent_fd, follow_symlinks=False).
- Preserving fresh recover_begin authorization before Work/parent/leaf operations.
- Preserving idempotency lock and committed-session conflict check.
- Retaining PREPARED intent and quota when Work/parent is unavailable, I/O is blocked, identity mismatches, or an unbound object requires quarantine.
- Requiring exact recorded identity cleanup and parent fsync before calling the ledger terminal transition.
- Passing only the explicit durable outcomes RECOVERED_STAGING_ABSENT or RECOVERED_STAGING_CLEANUP_DURABLE to the ledger transition.

## Static readback check
Sandbox read-probe returned 5,981 characters and confirmed:
- recover_prepared_begin_intent_v4 is present.
- The v3 broad outer FileNotFoundError-to-actual=None pattern is absent.
This is only file readback, not proof of Python syntax, behavior or integration.

## Known limitations / remaining review
1. No compile, pytest, fault injection, crash/restart, multiprocess or race test was run. No Python runner is exposed through the available Sandbox tool set.
2. No canonical GitHub source file was changed. Candidate remains isolated Sandbox code.
3. F01 ancestry/ACL and lock-root trust are still BLOCKED. The candidate must not be wired until that gate passes.
4. unlink_regular currently performs identity observation and unlink as separate namespace operations. Its safety still depends on F01 proving the staging namespace cannot be concurrently mutated by an untrusted principal; adversarial namespace race tests remain required.
5. The BEGIN create-then-verify orphan defect is not fixed by this recovery-only candidate. If no identity was recorded and a staging entry exists, v4 quarantines and retains PREPARED/quota; a separately approved quarantine workflow/operator recovery path is still required.
6. The exact ledger abort_begin_intent transaction semantics, row-count conditions, audit/quota atomicity and schema compatibility still require executable tests and review.
7. Windows upload remains disabled; no native Windows handle-relative backend exists in the inspected candidate set.

## Required next tests
- Work root missing => WORK_UNAVAILABLE, no ledger transition.
- Parent missing => PARENT_UNAVAILABLE, no ledger transition.
- Exact leaf ENOENT under opened parent => terminal transition once.
- PermissionError / generic OSError at each open/stat stage => blocked, no terminal transition.
- Unbound object => quarantine-required, no unlink, reservation retained.
- Recorded identity mismatch/replacement => no unlink, reservation retained.
- Exact recorded identity => unlink + parent fsync before ledger terminal transition.
- Core denial => no filesystem operations.
- Retry after transient Work/parent outage => idempotent, no duplicate release.
- Concurrent recovery and BEGIN retry => shared lock and ledger transaction prevent duplicate transition.
- Crash after unlink/fsync but before ledger commit => retry observes absence and terminalizes exactly once.

## Disposition
This is an isolated remediation candidate, not implementation acceptance. F02 remains PARTIAL / NOT VERIFIED; both HIGH findings remain open pending tested remediation. F01/F03/F04 remain blocked. Work28 remains ACTIVE / INTEGRATION BLOCKED / NOT RELEASED; Execution Gate CLOSED.
