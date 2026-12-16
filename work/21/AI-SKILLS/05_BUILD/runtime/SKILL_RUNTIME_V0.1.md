# Skill Runtime v0.1 — Loader, Tool Binding, Executor (Work 21)

Status: IMPLEMENTED OFFLINE / FOLLOW-UP HARDENING AUTHORED / CURRENT HEAD NOT RE-TESTED / NOT WIRED TO LIVE MCP
Module: `AI-SKILLS/05_BUILD/runtime/skill_runtime_v01.py` (runtime logic uses the standard library; full Manifest Draft 2020-12 validation requires `jsonschema>=4.23,<5`)
Tests: `AI-SKILLS/05_TEST/test_skill_runtime_v01.py`; historical execution log `AI-SKILLS/06_EVIDENCE/WP-21-CONTRACT-05_RUNTIME_TESTS_LOG_20261215.md` (70/70 OK before follow-up hardening). Current branch-head tests are NOT RUN after the 2026-12-16 changes; see `AI-SKILLS/05_TEST/REVIEW_HANDOFF_WP-21-CONTRACT-05.md`.
Concurrency & write-integrity hardening: `AI-SKILLS/05_TEST/WP-21-CONTRACT-05_RUNTIME_CONCURRENCY_V0.1.md`

## What it does

Turns a packaged skill (`SKILL.md` + `skill-manifest.json`) into a runnable
unit for LLM-driven runtimes, with evidence-first guarantees:

1. **Loader** — `load_skill_package(dir)`
   - Reads and validates the manifest against the v0.1 contract (reuses `validate_skill_manifest_v01`).
   - Parses `SKILL.md` frontmatter; rejects name/description mismatch.
   - Computes `sha256` over `SKILL.md` bytes (source digest for lifecycle records).

2. **Tool binding** — `bind_file_tools(root, manifest)`
   - Binds logical refs to root-scoped file operations: `tool://sandbox_read`, `tool://sandbox_append`.
   - Enforces both `permissions.filesystem_scope` and the declared `tools[].ref`: only explicitly declared `tool://sandbox_read` / `tool://sandbox_append` refs are bound; `read` cannot bind append, and `read-write` does not imply undeclared tools.
   - Rejects absolute paths, `..` traversal and resolved escapes outside the root (mirrors the evidence-integrity rules).
   - Binding is explicit: the runtime never discovers or auto-binds tools, and never touches the network.

3. **Executor** — `execute_work_record_filing(package, ..., run_id, agent_id, root)`
   - Runs the packaged 3-step procedure under an **exclusive lock directory** (atomic `mkdir`) with owner-token release and **atomic append** (temp file + fsync + `os.replace`); a crash mid-write leaves the journal untouched (`FAILED`). Age-based stale-lock reclamation is intentionally disabled.
   - **Idempotency**: retries with the same `run_id` are skipped, never duplicated.
   - Enforces status vocabulary (`DONE/PASS/BLOCKED/DECISION/CHƯA XÁC MINH`) and `PASS` requires VERIFY evidence (`pass_without_evidence`).
   - Each entry records `Run ID`, `Agent ID`, `Entry Time`, `Entry Digest` (SHA-256); `verify_journal` re-checks digests and run_id uniqueness after every write; digest must occur exactly once as the final line of each entry.
   - Outcomes: `DONE` (byte-exact read-back + journal verification, or duplicate skipped), `MISMATCH`, `LOCKED`, `FAILED`, `BLOCKED` (canonical journal missing).
   - Every outcome carries a **draft** lifecycle rollout record (contracts v0.2 shape, `outcome`/`failure_codes`/`evidence_refs`, `source_digest` = SKILL.md hash).

## Loader contract (for any LLM runtime)

A runtime supports Work 21 skills if it can, for a package directory:

1. Parse `SKILL.md` frontmatter (`name`, `description`) and use the body as agent instructions.
2. Read `skill-manifest.json` and reject it unless it validates against `SKILL_MANIFEST_V0.1.schema.json`.
3. Map each logical `tools[].ref` to a concrete provider capability before execution; refuse unbound refs.
4. Execute the procedure with read-after-write verification; treat write acknowledgements as non-evidence.
5. Emit lifecycle records only as drafts; promotion/rollback stay governed by `SKILL_LIFECYCLE_DATA_CONTRACTS_V0.2` and Work 70.

## Integration boundary with ROOM-HOP MCP (not wired)

- The MCP sandbox adapters (port 8030) can expose `sandbox_read` / `sandbox_append` as tool endpoints bound to the Work's evidence root; the runtime's `bind_file_tools` is the reference semantics (root-scoped, traversal-safe).
- `room_hop_mcp/` and `execution_host/` are NOT modified in this change; wiring is a separate, explicitly authorized task.
- `draft_rollout_record` output can be submitted to the lifecycle validator (`validate_lifecycle_contracts_v02.py`) once records are persisted.

## Limits / non-claims

- The executor implements only the `work-record-filing` procedure; generic procedure interpretation is NOT implemented.
- No registry writes, no promotion, no rollback, no runtime network calls.
- A `DONE` outcome proves the journal entry was appended and read back exactly; it does not verify the truth of the entry's content.
- Local time in entries is the caller's responsibility; the runtime does not attest clocks.


## Lock recovery and failure policy

The lock is a sibling directory named `<journal-name>.lock`. Its `owner`
file contains a random ownership token. A process that cannot create the
directory returns `LOCKED`; it never reclaims a lock based on modification
time or presumed process age. This is deliberate: time-based reclamation
cannot distinguish a crashed process from a slow but live process.

If a process crashes while holding the lock, the directory may remain. Recovery
is an operator action and must be conservative:

1. Stop new runtime attempts against the affected journal.
2. Identify the exact lock directory and journal path; do not use broad wildcard
   deletion.
3. Establish from process/service supervision that no writer for that journal
   is still alive or able to resume.
4. Preserve the exact lock directory as evidence before removal. If `owner` is missing, empty or partial, preserve that state as evidence too; never infer that an owner-less lock is safe to delete.
5. Remove only that exact stale lock directory, then verify it is absent.
6. Re-run journal integrity verification before allowing another append.

If the operator cannot establish that no writer remains, do not remove the
lock; keep the journal blocked and escalate. This recovery procedure is not an
automated runtime capability and does not grant execution authority.


## Bound writer capability — K12 follow-up (2026-12-16)

The executor now calls the manifest-declared `tool://sandbox_append` callback for
the physical journal write. The executor no longer writes the journal directly.
The offline `bind_file_tools` adapter implements that callback as an atomic
append: read existing bytes, write existing bytes plus the supplied suffix to
a unique same-directory temporary file, flush + `fsync`, then `os.replace`.
The executor holds `JournalFileLock` across the callback and verifies the
result through the separately bound `tool://sandbox_read` callback.

This is an explicit capability contract: any future adapter replacing the local
file adapter must preserve root scoping and atomic append semantics, or must use
a separately versioned capability contract. A generic non-atomic append API
must not be substituted. The source and regression tests are authored on the
current PR head; they are NOT EXECUTED until Qw runs the current-head suite.


## Partial lock initialization — K13 follow-up (2026-12-16)

If atomic lock-directory creation succeeds but creation or writing of the
`owner` file fails, acquisition returns `LOCKED` and intentionally leaves the
lock directory in place. The directory may have no `owner` file or a partial
one. This is fail-closed, not an automatically recoverable stale lock.

Operator recovery must preserve the exact lock directory and its contents (or
the absence of `owner`) as evidence, establish independently that no writer
is alive or can resume, then remove only that exact lock directory and verify
journal integrity. The new owner-file creation failure regression test is
AUTHORED / NOT EXECUTED on the current PR head.


## Filesystem trust model and TOCTOU limitation — K11 (2026-12-16)

The current offline adapter validates that a resolved path is beneath the
configured root and rejects absolute paths, parent traversal and symlink
escapes observed during resolution. It then performs later file operations by
pathname. This does **not** eliminate a time-of-check/time-of-use (TOCTOU)
race if an untrusted concurrent actor can replace a checked path component
with a symlink or reparse point between validation and use.

Until a descriptor/handle-relative implementation with no-follow semantics is
implemented and independently verified, the adapter's supported trust model
is restricted to an operator-controlled workspace: the evidence root, every
parent directory, package directories and relevant path components must not be
writable or replaceable by untrusted actors during execution. This is an
environmental assumption, not a property enforced by the current Python code.

Do not use this adapter as a security boundary for shared multi-user,
hostile-writable or otherwise attacker-controlled directories. In those
environments, execution remains BLOCKED pending an OS-specific handle-relative
implementation and security review. Ka must confirm whether this restricted
trust model is acceptable for Work 21's intended offline use. K11 remains
NOT VERIFIED until that review and the deployment assumptions are recorded.


## K14 — task evidence declaration versus runtime verification

- The entry field `evidence_refs` is a list of reference strings supplied by the caller.
- For task status `DONE` or `PASS`, the executor rejects an empty list and rejects non-string/blank members. `PASS` also requires a non-empty string `verify` summary. Evidence references are serialized as a JSON array in the journal to preserve item boundaries.
- The runtime records these references; it does **not** dereference, authenticate, or prove their accessibility or truth. Independent evidence review remains external.
- Runtime `ExecutionOutcome.status == "DONE"` means only that journal append, exact read-back and journal-integrity verification succeeded. `ExecutionOutcome.task_status` separately carries the task status recorded in the entry.
- The runtime evidence marker `evidence://journal-readback` is distinct from caller-supplied task evidence references. Neither value alone establishes task acceptance.
- Regression coverage authored: DONE with no task evidence refs rejected; PASS with no task evidence refs rejected; malformed/blank references rejected; runtime and task status exposed separately.
- Status: AUTHORED / NOT EXECUTED on current PR head.


## K15 — journal record single-line integrity

- Journal headings, identity fields, timestamps, and rendered text fields must be single-line strings; CR/LF injection is rejected before the write capability is invoked.
- Evidence references must also be single-line strings. They are encoded as a JSON array to preserve boundaries.
- This prevents caller-controlled text from injecting a new `## ` heading that would split the journal into a forged block and invalidate or confuse digest verification.
- Regression tests cover multiline heading, text field and run identity rejection.
- Status: AUTHORED / NOT EXECUTED on current PR head.


## K16 — bound reader capability is the only read path

- The executor must use the declared `tool://sandbox_read` capability for both baseline reads and post-append read-back; it must not bypass the binding with direct pathname reads.
- The offline adapter maps file read failures to `journal_read_failed`. An unavailable baseline read returns runtime `BLOCKED` without writing; an unavailable read-back returns `MISMATCH`, never `DONE`.
- Regression tests cover bound-reader invocation, baseline read failure and post-write read-back failure.
- Status: AUTHORED / NOT EXECUTED on current PR head.


## K17 — persisted record filename/identity binding

- When loading a persisted rollout record, require a valid `record_id` and require the filename to equal `<record_id>.json`.
- This prevents a record stored under one filename from claiming another identity, which could obscure duplicate detection or mislead operators inspecting the append-only store.
- Regression tests cover mismatched filename and invalid embedded record_id.
- Status: AUTHORED / NOT EXECUTED on current PR head.
