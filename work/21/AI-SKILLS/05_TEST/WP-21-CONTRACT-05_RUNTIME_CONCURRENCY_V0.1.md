# WP-21-CONTRACT-05 — Runtime Concurrency & Write Integrity

Status: IMPLEMENTED OFFLINE / FOLLOW-UP HARDENING AUTHORED / CURRENT HEAD NOT RE-TESTED / WIRING NOT AUTHORIZED
Scope: harden the Work 21 skill runtime write path per the Vinh decision of 2026-12-15 (approved within Work 21). No wiring to ROOM-HOP Core, no changes to `room_hop_mcp/`, `execution_host/`, no shared MCP tools, no Core restart.
Module: `AI-SKILLS/05_BUILD/runtime/skill_runtime_v01.py`

## Mechanisms implemented (Phase 1)

- **Append-only**: the executor reads current content under lock and writes `current + separator + new block`; existing bytes are never rewritten.
- **Root containment**: all journal paths resolve through `resolve_scoped_path` — absolute paths, `..` traversal, and symlink escapes are rejected with `path_escape_rejected`.
- **File Lock**: `JournalFileLock` — exclusive lock directory via atomic `mkdir`, owner-token release, timeout returns `LOCKED`. No automatic stale-lock reclaim: age cannot distinguish a crashed process from a slow live holder. A retained lock fails closed and requires explicit operator recovery.
- **Atomic append**: write-to-temp + `fsync` + `os.replace` in the same directory; a crash mid-write leaves the journal untouched and no temp file behind.
- **Idempotency key**: every write carries a caller-supplied `run_id`; a retry with the same `run_id` is skipped (`duplicate_skipped=True`, status still `DONE`), so agent retries never duplicate entries.
- **Entry identity & digest**: each block records `Run ID`, `Agent ID`, `Entry Time`, and an SHA-256 `Entry Digest` over the block without the digest line. Exactly one digest marker must be the final line; trailing bytes are rejected.
- **Journal verification after every write**: `verify_journal` re-parses the whole journal — digest validity per entry and `run_id` uniqueness — any error means `MISMATCH`, never `DONE`.
- **Error statuses**: write failures return exactly `MISMATCH` (read-back or journal check), `LOCKED` (lock timeout) or `FAILED` (I/O error mid-write); `BLOCKED` remains for a missing canonical journal; `DONE` only after byte-exact read-back plus journal verification.

## Historical execution evidence (before 2026-12-16 follow-up hardening)

| Criterion | Test | Result |
|---|---|---|
| Một Agent ghi | `test_single_agent_done_with_readback_and_journal_check` | PASS |
| Nhiều Agent ghi đồng thời | `ConcurrentMultiAgentTests.test_many_agents_write_without_interleaving` (8 threads) | PASS |
| Mất tiến trình giữa lúc ghi | `test_crash_during_write_returns_failed_and_journal_untouched` | PASS |
| Path traversal và symlink | `test_rejects_parent_traversal`, `test_rejects_symlink_escape`, `test_rejects_absolute_path` | PASS |
| Retry và ghi trùng | `IdempotencyTests.test_retry_with_same_run_id_skips_second_write` | PASS |
| Journal sau mỗi lần ghi | `verify_journal` invoked inside the executor; `test_detects_tampered_entry_digest` | PASS |

Historical author execution log: `AI-SKILLS/06_EVIDENCE/WP-21-CONTRACT-05_RUNTIME_TESTS_LOG_20261215.md` (70/70 tests OK, exit 0, Python 3.12). This predates the lock, digest, Discovery and persistence follow-up changes and does not verify the current branch head.

## Not used as evidence

The previous `20/20` result of `bind_file_tools` is NOT cited as evidence for the new mechanisms; every mechanism above has its own executed test in the linked log.

## Phase 3 — Wiring into ROOM-HOP: NOT AUTHORIZED

Requires a separate biên bản with Ka (security/write-permission review), Qw (independent testing), Xu (orchestration and evidence confirmation), and Work 70 (execution authority control). Until then: no changes to `room_hop_mcp/`, `execution_host/`, no shared MCP tools, no Core restart.

## Limits / non-claims

- `DONE` proves the entry was appended atomically, read back byte-exact and journal-verified; it does not verify the truth of the entry's content.
- Age-based stale-lock reclaim is disabled. A crash may leave a lock directory. The documented recovery procedure requires operator confirmation that no writer remains, preservation of lock evidence, removal of only the exact lock directory, and journal verification.
- Existing concurrency test covers threads within one process only. OS-process contention has not yet been independently tested and remains a Qw acceptance requirement before merge.
- The runtime remains offline: no MCP exposure, no registry writes, no lifecycle execution.


## Current-head verification gate (2026-12-16)

Follow-up changes and regression tests are authored but **NOT EXECUTED** in this session. Qw must run the complete current branch-head suite, then run a separate multi-process contention test against one shared journal path. The multi-process test must demonstrate that only one writer holds the lock at a time, the other receives `LOCKED` or waits then proceeds, the final journal has no interleaving, and `verify_journal` returns no errors. Capture interpreter/version, commands, full output, exit code and test artifact digest. Ka must review lock recovery and filesystem assumptions. Until then the current branch head remains NOT VERIFIED.


## K14 regression cases added (AUTHORED / NOT EXECUTED)
- DONE without task evidence refs → reject with task_evidence_refs_missing.
- PASS without task evidence refs → reject with task_evidence_refs_missing.
- Blank/non-string evidence ref → reject with evidence_refs_invalid.
- Runtime outcome DONE with task status PASS → expose runtime status and task_status separately.
- Journal persists caller-declared Evidence Refs separately from evidence://journal-readback.
