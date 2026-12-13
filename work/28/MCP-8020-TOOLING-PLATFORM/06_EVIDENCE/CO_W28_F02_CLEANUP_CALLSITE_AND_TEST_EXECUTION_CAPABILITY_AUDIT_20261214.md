# Work 28 — F02 cleanup callsite and executable-test capability audit

Date: 2026-12-14 (GMT+07:00)
Owner: Co — End-to-end Technical Delivery Owner / Lead Implementer
Status: STATIC SOURCE READBACK ONLY / NO PATCH / NO TEST EXECUTION

## Scope

Read the following isolated Sandbox candidates and tests under `MCP-8020-TOOLING-PLATFORM/`:
- `04_CODE/sandbox_upload_fs_backend_posix_v1.py`
- `04_CODE/sandbox_upload_posix_adapter_v1.py`
- BEGIN v1 and v2-intent-first candidates
- PREPARED-BEGIN recovery v3 candidate
- ABORT/recovery v1 and v2-store candidates
- CHUNK lifecycle v1/v2 candidates
- durable publication adapter and primitive
- legacy `sandbox_binary_upload_v1_ka_candidate_20261129.py`
- `05_TEST/test_sandbox_upload_handle_begin_intent_recovery_v3_contract.py`
- `05_TEST/test_sandbox_upload_posix_adapter_v1.py`

This is a source-level trace only. Sandbox readback does not prove source is wired, imported by the active service, or executed.

## 1. F01 unlink primitive — HIGH namespace-trust dependency

The backend exposes `PosixHandleBackend.unlink_file(parent_fd, name)`:
- It calls `os.stat(... follow_symlinks=False)`.
- It verifies only that the current entry is a regular file.
- It then calls `os.unlink(name, dir_fd=parent_fd)`.
- It does not accept or compare an expected device/inode identity.

No call to this identity-free API was found in the 12 isolated lifecycle/adapter modules read for this audit. This is a bounded source search, not proof about every possible importer or runtime callsite. Keep the method out of lifecycle use; preferably remove it or make it unavailable to upload code after all importers are reconciled.

The adapter's `unlink_regular(parent_fd, leaf, expected_identity)` compares device/inode before unlink and fsyncs the parent afterward. However, the comparison and `os.unlink` are separate pathname operations; the identity check is not an atomic inode-conditioned unlink. Its safety therefore depends on the F01 invariant that no untrusted principal can mutate/replace entries in the retained parent directory during the operation. Current F01 ancestry/ACL/lock-root evidence does not establish that invariant. Do not describe this as race-proof in an attacker-writable directory.

## 2. Lifecycle callsite trace

The isolated handle-based BEGIN, PREPARED recovery, ABORT/recovery and FINALIZE/recovery candidates reviewed use `unlink_regular` with recorded identities at the visible cleanup callsites. The CHUNK candidates do not unlink staging entries. The durable publication candidate removes staging only after checking the staging identity against the published identity and recording the final identity.

The older `sandbox_binary_upload_v1_ka_candidate_20261129.py` still contains pathname cleanup calls (`staging.unlink()` and `Path(row["staging_path"]).unlink(...)`). It is an older candidate and was not proven wired into the active service in this audit. It must not be promoted or used as a substitute for the handle-only lifecycle.

## 3. F02 BEGIN orphan finding remains OPEN

The current intent-first BEGIN candidate still contains:
- `created_identity = None` before create;
- assignment only after `work.create_exclusive(...)` returns;
- outer exception branch that aborts the PREPARED intent when `created_identity is None`.

The POSIX backend creates the directory entry with `os.open(O_CREAT | O_EXCL | O_NOFOLLOW)` and then verifies the opened fd. If verification fails after creation, the backend closes the fd and raises without returning the identity or removing/quarantining the new entry. BEGIN can therefore mark the intent ABORTED while the newly created staging entry remains unbound. PREPARED recovery v3 cannot subsequently recover an intent that has already been changed to ABORTED.

Required correction remains: when creation may have happened but identity is unknown, leave the intent PREPARED. Only fresh-authorized recovery may inspect the deterministic staging locator through F01-approved retained handles; absent entry permits reservation release, an unbound entry requires quarantine, and only a known exact identity may be removed. Add the seven fault-injection cases in the prior remediation design and execute them.

## 4. Test quality and execution capability

- `test_sandbox_upload_handle_begin_intent_recovery_v3_contract.py` is explicitly a static source-contract test; it checks strings/order and is not behavioral fault-injection evidence.
- `test_sandbox_upload_posix_adapter_v1.py` contains real POSIX filesystem unit tests, including create/promote/readback, replacement detection and symlink rejection. Its presence is not evidence that this session executed it.
- The connected ROOM-HOP 8030 tool inventory available in this session exposes Sandbox list/read/read-probe/create/write/append/delete and meeting/context tools. It exposes no Python execution, shell, pytest, or test-run action. The similarly named `mcp8020_run_tests_tool_v1.py` is only a file in the Sandbox inventory; it is not an available connected tool in this session.
- Therefore no test, compile, crash/restart, concurrency or adversarial execution is claimed. A PC/VS Code or separately authorized CI runner remains necessary for executable validation.

## 5. Gate decision

- F01: BLOCKED — ancestry/ACL/lock-root provenance and atomicity assumptions not established; Windows native backend absent.
- F02: PARTIAL / NOT VERIFIED — BEGIN create-then-verify orphan failure remains open; candidates are not service-integrated; no behavioral tests executed.
- F03/F04: BLOCKED — no change to the prior canonical-source findings.
- W10: observer/client integration not executed.
- Execution Gate: CLOSED. No release, activation or production upload.

**Signed:** Co — End-to-end Technical Delivery Owner / Lead Implementer
