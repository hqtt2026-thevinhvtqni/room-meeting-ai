# Work 28 F02 — BEGIN create/verify orphan remediation design
Date: 2026-12-14 (GMT+07:00)
Owner: Co — End-to-end Technical Delivery Owner / Lead Implementer
Status: REMEDIATION DESIGN / SOURCE PATCH NOT APPLIED / TESTS NOT EXECUTED
Related finding: CO-W28-20261213-004
Canonical delivery branch: co/w28-end-to-end-delivery-20261213
Canonical base branch: work/28-mcp-tooling-platform

## 1. Exact source path and failure sequence

Sandbox source readback paths:
- `MCP-8020-TOOLING-PLATFORM/04_CODE/sandbox_upload_fs_backend_posix_v1.py`
- `MCP-8020-TOOLING-PLATFORM/04_CODE/sandbox_upload_handle_begin_v2_intent_first_candidate.py`
- `MCP-8020-TOOLING-PLATFORM/04_CODE/sandbox_upload_handle_begin_intent_recovery_v3_candidate.py`

Observed failure sequence:
1. `PosixHandleBackend.create_exclusive()` calls `os.open(... O_CREAT | O_EXCL | O_NOFOLLOW ...)`; the directory entry is created before descriptor verification.
2. If `_verify_regular(fd)` raises, `create_exclusive()` closes the descriptor and re-raises. It does not return the created identity and does not remove the entry.
3. BEGIN assigns `created_identity` only after `work.create_exclusive()` returns.
4. The outer BEGIN exception handler reloads session and intent. When no session exists, intent is PREPARED and `created_identity is None`, it currently calls `ledger.abort_begin_intent(...)`.
5. The PREPARED recovery candidate only scans PREPARED intents. After premature ABORTED transition, the unbound staging entry is no longer eligible for that recovery path.

Impact: an unbound staging object may remain while the durable reservation is released and the intent becomes terminal. This can create filesystem/ledger/quota/audit inconsistency.

## 2. Minimal fail-closed correction

In the outer BEGIN exception handler:
- If no committed session exists and the current intent remains PREPARED:
  - If `created_identity is None`, do not call `abort_begin_intent`; leave the durable intent PREPARED and propagate the original error. This applies both to a failure before file creation and to create-then-verify failure because the caller cannot distinguish them safely.
  - If `created_identity` is known, attempt cleanup only through retained F01-approved handles and `unlink_regular(parent_fd, leaf, created_identity)`. Flush the staging parent after unlink.
  - If the exact identity is removed, or the locator/parent is authoritatively absent, resolve the intent through the ledger's conditional abort transition. If identity differs, object type is unexpected, handle access fails, or durability cannot be established, leave PREPARED and retain reservation for authorized recovery.
- Never unlink an unbound staging object by filename.
- Never convert a cleanup exception into a successful abort.
- Preserve ambiguous-commit readback logic and the stable idempotency lock.

Recovery behavior:
- Obtain fresh Core `recover_begin` authorization before any filesystem lookup.
- Re-read PREPARED intent and session after acquiring the same idempotency lock.
- If the deterministic staging locator is absent, atomically abort the PREPARED intent and release reservation exactly once.
- If the locator exists but no trusted device/inode was durably recorded, quarantine and keep PREPARED/reservation; do not unlink by name.
- If a recorded identity exists, unlink only that exact regular-file identity and fsync the parent before the terminal ledger transition.
- Any authorization, ledger, identity or filesystem ambiguity remains fail-closed.

## 3. Required executable regression/fault-injection tests

1. **Create succeeds, verification fails:** monkeypatch descriptor verification to raise after `os.open`; assert staging leaf remains, intent remains PREPARED, reservation remains, no unlink-by-name and no ABORTED transition.
2. **Failure before create:** force `os.open` to fail before entry creation; assert PREPARED remains until authorized recovery proves locator absent; then assert one terminal transition and one reservation release.
3. **Identity recorded, later BEGIN step fails:** force the ledger/session commit path to fail after identity persistence; assert cleanup uses exact recorded inode, parent fsync occurs before abort, and quota is released once.
4. **Recovery authorization denied/unavailable:** assert no filesystem stat/open/unlink occurs and PREPARED + reservation remain unchanged.
5. **Idempotent recovery/retry:** run recovery twice; first resolution is durable, second is a safe no-op/conflict with no duplicate quota release or audit mutation.
6. **Identity mismatch / replacement:** replace staging leaf with another inode before recovery; assert recovery refuses unlink, keeps intent and reservation, and records/returns a quarantine-required failure.
7. **Ledger/audit/quota consistency:** assert every terminal state has no owned staging object; every unresolved PREPARED intent retains reservation; exactly one audit transition and no negative/double release under concurrent retry.

Tests must execute against exact candidate bytes with injected OS/ledger failures. Static source-string assertions are insufficient. Add process-crash/restart tests at the F02 contract's A–I durability boundaries after the focused regressions pass.

## 4. F01 dependency and non-goals

This correction does not make the POSIX backend F01-approved. The backend still validates only the final root/child directories with owner and mode-bit checks; it does not establish a trusted ancestor chain, ACL/effective-access policy or separately provisioned lock-root provenance. The F01 remediation work package requires those controls and a native Windows handle-relative backend. Windows upload remains disabled.

No shared Sandbox/repository tree may be used as the upload root. No ACL, directory, service identity or OS changes are authorized by this source-only remediation design.

## 5. Execution record and current disposition

- Exact Sandbox source readback was performed on 2026-12-14.
- Canonical GitHub branch comparison was rechecked: Co branch remains 14 commits ahead / 0 behind the canonical branch at base `34da531f6be368e24c09529a45b8d25636fe28e2`; the current Co branch changes are documentation/evidence only.
- No candidate source was modified or promoted.
- No local clone/runtime execution is available in this session; no compile, pytest, fault injection, crash/restart, Core authorization, MCP tools/list, Windows test, CI run or deployment was performed.

Disposition:
- F02: PARTIAL / NOT VERIFIED; HIGH BEGIN orphan finding OPEN.
- F01: BLOCKED.
- F03: BLOCKED / dedicated Core upload authority absent from inspected canonical source.
- F04: BLOCKED / four binary upload tools not implemented or registered in inspected canonical source.
- W10: test-client boundary prepared, not connected or executed.
- Work 28: ACTIVE / INTEGRATION BLOCKED / NOT RELEASED.
- Execution Gate: CLOSED.

This report is a remediation design and source-readback record, not implementation, test evidence, security approval or acceptance.
