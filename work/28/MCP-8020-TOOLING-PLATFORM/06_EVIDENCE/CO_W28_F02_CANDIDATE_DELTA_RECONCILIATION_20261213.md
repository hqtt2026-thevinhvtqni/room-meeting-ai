# W28 F02 Candidate Delta Reconciliation
Date: 2026-12-13 (Asia/Ho_Chi_Minh)
Owner: Co — End-to-end Technical Delivery Owner / Lead Implementer
Status: SANDBOX SOURCE READBACK / NOT EXECUTED / NOT INTEGRATED

## 1. Purpose

Reconcile dated 2026-12-08 F02 source-audit findings against the current Sandbox candidate bytes. This note corrects stale source statements where newer candidate code is now present, without promoting static source presence to test PASS or lifecycle acceptance.

## 2. F02-XA-01 — lock directory entry durability

The 2026-12-08 `KA_W28_F02_CROSS_MODULE_SOURCE_AUDIT_20261208.md` states that `PosixWorkHandle.lock_upload()` does not fsync the lock directory after creating a persistent lock entry.

Current Sandbox readback of `04_CODE/sandbox_upload_posix_adapter_v1.py` shows:
- creation uses `O_CREAT | O_EXCL`, with open-existing fallback on `FileExistsError`;
- the opened descriptor is checked as a regular file and ownership/mode are checked;
- `os.fsync(lock_directory_fd)` is called before `fcntl.flock(... LOCK_EX)`;
- the named entry is re-statted with `follow_symlinks=False` and compared to the opened inode identity;
- lock files are retained rather than unlinked.

Current Sandbox test source `05_TEST/test_sandbox_upload_fs_backend_posix_v1.py` contains a static assertion that O_EXCL, directory fsync-before-flock, no-follow stat and opened identity checks are present. `test_sandbox_upload_posix_adapter_v1.py` also contains a lock persistence test.

**Updated disposition:** the specific missing-fsync source finding is stale for the current Sandbox candidate and should be marked **SOURCE REMEDIATION PRESENT / EXECUTION NOT VERIFIED**. The static test exists but has not been executed in this reconciliation. This does not prove power-loss durability, multiprocess serialization or F01 lock-root trust.

## 3. F02-XA-02 — BEGIN crash-window orphan staging

The 2026-12-08 cross-module audit identifies a durable orphan staging object risk between staging fsync and ledger commit.

Current Sandbox readback adds:
- `04_CODE/sandbox_upload_handle_begin_intent_recovery_v3_candidate.py`;
- `05_TEST/test_sandbox_upload_handle_begin_intent_recovery_v3_contract.py`;
- the earlier intent-first BEGIN candidate and V2 store candidate.

The v3 recovery candidate requires a PREPARED intent, derives the same principal/Work/idempotency lock key, obtains fresh `recover_begin` authorization before filesystem access, compares the persisted staging locator and recorded device/inode, quarantines an unbound staging object, unlinks only the exact recorded identity and flushes the parent before aborting the intent.

Its tests are static source-contract assertions. The recovery routine is still a separate candidate; the evidence says it is not integrated into the canonical lifecycle/service. No crash injection or recovery execution was observed.

**Updated disposition:** a source-level PREPARED-intent recovery candidate and static tests now exist; the orphan crash window remains **NOT VERIFIED / INTEGRATION BLOCKED** until exact V2 store API compatibility, service wiring, crash injection and independent readback pass.

## 4. Remaining F02 integration blockers

- The V2 SQLite store, BEGIN, CHUNK, ABORT/recovery and durable publish candidates must be reconciled to one exact API and transaction model.
- Existing audit evidence identifies legacy `ledger.transition`, `ledger.db` and `ledger.audit` calls in older abort/publish paths; no complete compatible composition was demonstrated in this readback.
- BEGIN recovery v3 remains a separate module, not proven to be called by service startup/recovery.
- POSIX lock-root provenance/ancestry and the F01 trust chain remain blocked.
- Native Windows handle-relative backend is absent; POSIX-only candidate cannot enable Windows upload.
- F03 Core upload authority/finalize-revoke serialization and F04 binary handler/registration remain blocked.

## 5. Evidence limits

This was Sandbox text readback only. No code was changed in Sandbox. No raw file SHA-256, compile, pytest, database migration, crash/power-loss test, multiprocess test, live Core call, MCP tools/list, runtime upload, Windows execution or independent QA was performed. Sandbox candidate presence is not canonical GitHub source and cannot be treated as implementation acceptance.

## 6. Decision

- F02-XA-01: **STALE SOURCE FINDING; CURRENT SANDBOX CANDIDATE CONTAINS O_EXCL + DIRECTORY FSYNC + INODE RECHECK; NOT EXECUTED**.
- F02-XA-02: **NEWER PREPARED-INTENT RECOVERY CANDIDATE EXISTS; NOT INTEGRATED / NOT EXECUTED**.
- F02 overall: **PARTIAL / NOT VERIFIED**.
- F01 remains BLOCKED; F03/F04 remain BLOCKED.
- Work28 remains ACTIVE / INTEGRATION BLOCKED / NOT RELEASED; Execution Gate CLOSED.

**Signed:** Co — End-to-end Technical Delivery Owner / Lead Implementer
