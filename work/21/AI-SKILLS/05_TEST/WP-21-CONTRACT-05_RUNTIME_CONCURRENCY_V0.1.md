# WP-21-CONTRACT-05 — Runtime Concurrency & Write Integrity

Status: IMPLEMENTED OFFLINE / TESTED WITH EXECUTION LOG / WIRING NOT AUTHORIZED
Scope: harden the Work 21 skill runtime write path per the Vinh decision of 2026-12-15 (approved within Work 21). No wiring to ROOM-HOP Core, no changes to `room_hop_mcp/`, `execution_host/`, no shared MCP tools, no Core restart.
Module: `AI-SKILLS/05_BUILD/runtime/skill_runtime_v01.py`

## Mechanisms implemented (Phase 1)

- **Append-only**: the executor reads current content under lock and writes `current + separator + new block`; existing bytes are never rewritten.
- **Root containment**: all journal paths resolve through `resolve_scoped_path` — absolute paths, `..` traversal, and symlink escapes are rejected with `path_escape_rejected`.
- **File Lock**: `JournalFileLock` — exclusive lock file via `O_CREAT|O_EXCL` (portable), stale-lock reclaim after `stale_lock_seconds` (crashed holder), timeout returns `LOCKED`.
- **Atomic append**: write-to-temp + `fsync` + `os.replace` in the same directory; a crash mid-write leaves the journal untouched and no temp file behind.
- **Idempotency key**: every write carries a caller-supplied `run_id`; a retry with the same `run_id` is skipped (`duplicate_skipped=True`, status still `DONE`), so agent retries never duplicate entries.
- **Entry identity & digest**: each block records `Run ID`, `Agent ID`, `Entry Time`, and an SHA-256 `Entry Digest` over the block without the digest line.
- **Journal verification after every write**: `verify_journal` re-parses the whole journal — digest validity per entry and `run_id` uniqueness — any error means `MISMATCH`, never `DONE`.
- **Error statuses**: write failures return exactly `MISMATCH` (read-back or journal check), `LOCKED` (lock timeout) or `FAILED` (I/O error mid-write); `BLOCKED` remains for a missing canonical journal; `DONE` only after byte-exact read-back plus journal verification.

## Independent verification criteria (Phase 2) — all RUN in sandbox

| Criterion | Test | Result |
|---|---|---|
| Một Agent ghi | `test_single_agent_done_with_readback_and_journal_check` | PASS |
| Nhiều Agent ghi đồng thời | `ConcurrentMultiAgentTests.test_many_agents_write_without_interleaving` (8 threads) | PASS |
| Mất tiến trình giữa lúc ghi | `test_crash_during_write_returns_failed_and_journal_untouched` | PASS |
| Path traversal và symlink | `test_rejects_parent_traversal`, `test_rejects_symlink_escape`, `test_rejects_absolute_path` | PASS |
| Retry và ghi trùng | `IdempotencyTests.test_retry_with_same_run_id_skips_second_write` | PASS |
| Journal sau mỗi lần ghi | `verify_journal` invoked inside the executor; `test_detects_tampered_entry_digest` | PASS |

Execution log with full output: `AI-SKILLS/06_EVIDENCE/WP-21-CONTRACT-05_RUNTIME_TESTS_LOG_20261215.md` (70/70 tests OK, exit 0, Python 3.12).

## Not used as evidence

The previous `20/20` result of `bind_file_tools` is NOT cited as evidence for the new mechanisms; every mechanism above has its own executed test in the linked log.

## Phase 3 — Wiring into ROOM-HOP: NOT AUTHORIZED

Requires a separate biên bản with Ka (security/write-permission review), Qw (independent testing), Xu (orchestration and evidence confirmation), and Work 70 (execution authority control). Until then: no changes to `room_hop_mcp/`, `execution_host/`, no shared MCP tools, no Core restart.

## Limits / non-claims

- `DONE` proves the entry was appended atomically, read back byte-exact and journal-verified; it does not verify the truth of the entry's content.
- Stale-lock reclaim uses mtime age only; it cannot detect a live-but-slow holder holding longer than `stale_lock_seconds` — defaults are tuned for the documented timeout behavior.
- Concurrency tests cover one process with threads; multi-process contention relies on the same `O_EXCL` lock semantics and is verified at wiring time.
- The runtime remains offline: no MCP exposure, no registry writes, no lifecycle execution.
