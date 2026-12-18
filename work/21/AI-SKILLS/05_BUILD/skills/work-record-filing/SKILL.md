---
name: work-record-filing
description: File an execution record for a ROOM-HOP Work. Reads the canonical records, appends a journal entry with concrete evidence references, then read-back verifies byte for byte before claiming DONE. Use whenever an AI agent must record work progress, handoffs, or verification results in a Work's official journal.
---

# Work Record Filing — ROOM-HOP Work Skill

A reusable ROOM-HOP skill for filing Work execution records. This skill describes
a working method only: it grants no runtime, registry, or lifecycle authority.

## When to use

- An AI agent finished a meaningful activity inside a Work and must record it.
- A handoff, decision application, or verification result must be logged.
- Any request to "ghi nhật ký", "lập hồ sơ", or "record this in the Work".

Read `AGENTS.md` §06 first: the Work's canonical journal file is the single
timeline; never create a competing journal file.

## Inputs

- `work_id`: identifier of the target Work.
- `entry`: journal entry content (reason, action, result, task status, verification summary, `evidence_refs`, next steps). For task status `DONE` or `PASS`, `evidence_refs` must be a non-empty list of non-empty reference strings; `PASS` also requires a non-empty verification summary.

## Preconditions

1. The canonical journal file of the target Work is known and readable.
2. You have write access to the Work records area.
3. The entry already lists concrete, accessible evidence references (paths,
   commits, commands, test results). An entry without evidence is not DONE.

## Procedure

1. **READ baseline.** Read the target Work manifest and the canonical journal
   file to confirm file identity and capture the current tail.
2. **APPEND entry.** Append the prepared journal entry to the canonical
   journal file by invoking the declared `tool://sandbox_append` capability.
   The capability performs the append atomically.
   The offline adapter implements this with a same-directory temporary file,
   `fsync`, and atomic replace while the executor holds the journal lock. Use
   the template in `references/journal-entry-template.md`.
3. **READ-BACK verify.** Read the journal file again and compare the appended
   entry against the prepared content byte for byte.

## Evidence rules (mandatory)

- A journal entry is DONE only after an exact read-back. Tool write
  acknowledgements alone are never evidence. The bound append capability is
  the physical writer; the executor must not bypass it with a second write path.
- Task statuses must match reality: use `DONE`, `PASS`, `BLOCKED`, `DECISION`, or
  `CHƯA XÁC MINH`. For `DONE`/`PASS`, declare one or more concrete `evidence_refs`;
  `PASS` also requires a verification summary.
- The runtime validates only that references are declared as non-empty strings. It
  does not dereference, authenticate, or prove their accessibility or truth.
- Distinguish task status from runtime status. Runtime `DONE` means the journal
  append, exact read-back and journal-integrity check succeeded; it does not mean
  the underlying task is DONE or PASS. Distinguish performed, checked, tested,
  and accepted as separate claims.

## Failure handling

- **Read-back mismatch:** report `MISMATCH`, do not claim DONE, retry at most
  once, then escalate to the work orchestrator.
- **Canonical journal missing/unreadable:** stop without writing; report the
  missing canonical path to the work orchestrator.

## Boundaries

- Never edit `XU_CORE.md` or `XU_MEMORY.md` (requires CORE_EDIT_AUTH).
- Never record another Work's events into this Work's journal.
- This skill files records; it does not promote, rollback, or execute lifecycle
  actions. Lifecycle records stay governed by
  `SKILL_LIFECYCLE_DATA_CONTRACTS_V0.2`.

## Verification checks

| check_id | kind | evidence |
|---|---|---|
| readback-match | exact_readback | evidence://journal-readback |
| evidence-refs-declared | field_check | evidence://entry-evidence-refs |

## Portability notes

- Claude Code / compatible agents: this `SKILL.md` is the loadable entry point.
- OpenAI-based agents: see `agents/openai.yaml` for the adapter mapping.
- Other LLM runtimes: paste this file's body as system/instruction context and
  map `tool://sandbox_read` / `tool://sandbox_append` to your own file tools.
