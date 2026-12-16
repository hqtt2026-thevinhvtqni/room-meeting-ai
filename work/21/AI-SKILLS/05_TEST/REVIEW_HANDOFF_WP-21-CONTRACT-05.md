# Review Handoff — WP-21-CONTRACT-05/06 (PR #121, DRAFT)

Status: HANDOFF FOR INDEPENDENT REVIEW / ALL REVIEW ITEMS NOT VERIFIED
PR: #121 (`vibe/skill-manifest-v01-954559` → `main`), intentionally kept DRAFT until this gate completes.
Decision reference: `BIEN_BAN_W21.md` → `W21-20261215-DECISION-REVIEW-GATE`.

## Scope under review

Current branch head is recorded in the latest addendum below. Scope: files under `work/21/` only. No changes to `room_hop_mcp/`, `execution_host/`, or `core/` (Phase 3 NOT AUTHORIZED).

## Ka — Security review checklist (all NOT VERIFIED)

| # | Item | Where | Status | Finding |
|---|---|---|---|---|
| K1 | Lock exclusivity: `O_CREAT\|O_EXCL` semantics, TOCTOU on stale reclaim | `skill_runtime_v01.py` → `JournalFileLock` | NOT VERIFIED | |
| K2 | Crash recovery policy: stale lock is not auto-reclaimed; manual recovery preserves lock directory even if owner metadata is missing/partial | `JournalFileLock` + runtime recovery doc | NOT VERIFIED | K13 test/docs authored; execution pending |
| K3 | Atomic append: bound `sandbox_append` performs temp+fsync+`os.replace` in same directory; executor verifies exact read-back | `bind_file_tools` + executor callback | NOT VERIFIED | K12 source correction authored; current-head tests pending |
| K4 | Path containment: absolute, `..`, symlink escape; package and package-file containment | `resolve_scoped_path`, discovery | NOT VERIFIED | Static checks exist; they do not close TOCTOU races |
| K5 | Idempotency: `run_id` uniqueness scan under lock; retry cannot duplicate or overwrite | executor | NOT VERIFIED | |
| K6 | Digest integrity: SHA-256 over block; exactly one final digest line; trailing bytes rejected | `format_journal_entry`, `verify_journal` | NOT VERIFIED | Follow-up tightens parser |
| K7 | Authority boundary: `authority.grants_execution` const false; draft rollout records never executed | schema + `draft_rollout_record` | NOT VERIFIED | |
| K9 | Least-privilege binding: only declared tool refs are bound, additionally constrained by filesystem scope | `bind_file_tools` | NOT VERIFIED | Follow-up authored; test added for undeclared append ref |
| K12 | Executor invokes the declared append callback; adapter owns atomic physical write and read-back verifies result | executor + `bind_file_tools` | NOT VERIFIED | Source correction and regression tests authored; Qw must execute |
| K13 | Owner-file initialization failure leaves a fail-closed lock; recovery preserves missing/partial owner metadata as evidence | `JournalFileLock` + recovery doc | NOT VERIFIED | Ownerless-lock regression test and recovery wording authored; Qw/Ka pending |
| K11 | TOCTOU threat model is explicit; no claim of race-proof containment; restricted trusted-root assumption accepted or implementation blocked | runtime trust-model section | NOT VERIFIED | Restricted-root assumption documented; Ka must decide suitability |
| K10 | Manifest validator rejects malformed nested types without crashing and never returns PASS when Draft 2020-12 engine is missing | `validate_skill_manifest_v01.py` | NOT VERIFIED | New malformed-shape + missing-dependency tests authored |
| K8 | No scope creep: diff touches only Work 21 files | PR diff | NOT VERIFIED |

Ka rule: any unresolved CRITICAL/HIGH finding blocks Ready-for-review.

## Qw — Independent QE reproduction (all NOT VERIFIED)

Environment: Python 3.12, install `jsonschema>=4.23,<5` (required for full manifest schema validation; the manifest validator now fails closed if unavailable).

```bash
git fetch origin vibe/skill-manifest-v01-954559
git checkout vibe/skill-manifest-v01-954559
cd work/21/AI-SKILLS/05_TEST
python3 -m unittest -v test_skill_runtime_v01.py test_work_record_filing_skill.py \
    test_skill_manifest_v01.py test_lifecycle_evidence_v02.py
# Record actual test count, interpreter/version, output and exit code; do not assume historical counts.
```

Checklist:

| # | Item | Expected evidence | Status |
|---|---|---|---|
| Q1 | Re-run the complete current suite on an independent checkout (includes WP-21-CONTRACT-06 and follow-up fixes) | own run log | NOT VERIFIED |
| Q2 | Treat historical author logs (70/70 and 80/80) as pre-follow-up evidence only; execute the patched head afresh | new run log + comparison | NOT VERIFIED |
| Q3 | Error-path behavior: `LOCKED` (hold lock, timeout), `FAILED` (simulated crash), `MISMATCH` (tampered read-back / tampered journal) | statuses match spec, never `DONE` | NOT VERIFIED |
| Q4 | Idempotency: same `run_id` twice → 1 entry; distinct run_ids → 2 entries | journal counts | NOT VERIFIED |
| Q5 | Traversal/symlink rejections incl. symlinked package directory, package files and rollout record files | explicit rejection codes | NOT VERIFIED |
| Q6 | Multi-process spot check (two OS processes contending the same journal); confirm crashed lock fails closed and document manual recovery | no interleaving; expected `LOCKED` on retained lock | NOT VERIFIED |
| Q7 | Least-privilege tool binding and duplicate Skill identity collision | undeclared tool ref is absent from bindings; every package sharing a duplicate `skill_id` is rejected | NOT VERIFIED |
| Q8 | Manifest validator robustness | malformed nested types return validation errors (not exceptions); missing `jsonschema` returns `dependency_missing:jsonschema`, never PASS | NOT VERIFIED |
| Q9 | Bound writer capability | prove executor invokes `tool://sandbox_append`; atomic adapter preserves existing bytes, removes temp files on failure, and read-back mismatch is never DONE | NOT VERIFIED |
| Q10 | Lock initialization failure | simulate owner-file creation and partial-write failures; expect `LOCKED`, retained lock directory, missing/partial owner metadata preserved, no false cleanup; inspect manual recovery evidence policy | NOT VERIFIED | New regression tests authored; run on current head |

Note: Q6 (multi-process) is beyond the automated thread tests and is exactly the area the runtime doc flags for wiring-time verification.

## Follow-up hardening status (authoring only — NOT EXECUTED)\n\n- Journal lock changed to atomic lock-directory creation with owner-token release. Age-based stale reclaim was removed to prevent evicting a slow live holder or deleting a successor's lock. A crash may leave a retained lock; it fails closed as `LOCKED` and requires explicit operator recovery.\n- Journal digest verification now requires exactly one digest marker on the final line and rejects trailing bytes.\n- Discovery rejects symlinked package directories and symlinked manifest/SKILL files; resolved package paths must remain under the skills root.\n- Rollout record persistence uses exclusive file creation (`O_EXCL`, `O_NOFOLLOW` when available), and loading rejects symlink record files.\n- New/updated tests were authored for these conditions. No Python runtime execution has been performed on this patched head; all follow-up behavior remains NOT VERIFIED. Historical 70/70 and 80/80 logs predate these changes and must not be used as proof for the patched head.\n\n## Verdict aggregation (Xu)

Fill after Ka + Qw finish. Ready-for-review requires all four conditions in the decision above.

| Condition | Status |
|---|---|
| Ka: no unresolved CRITICAL/HIGH security findings | NOT VERIFIED |
| Qw: independent confirmation of results and evidence | NOT VERIFIED |
| All findings have explicit PASS / FAIL / NOT VERIFIED status | IN PROGRESS |
| No scope outside Work 21 | PASS (K8 pending confirmation) |

## Draft — Biên bản wiring Giai đoạn 3 (CHƯA TRÌNH KÝ — không phải biên bản điều hành)

> This is a drafting aid only. It is NOT the canonical biên bản and MUST NOT be signed or executed until Phase 3 is authorized per Work 70. When authorized, its content moves into the separate biên bản created for that decision.

- Proposed scope: expose `sandbox_read` / `sandbox_append` semantics through the ROOM-HOP MCP sandbox adapter (8030), backed by `bind_file_tools(root, manifest)`; no registry writes; no lifecycle execution.
- Required sign-offs: Ka (security + write permissions), Qw (independent tests incl. multi-process contention), Xu (orchestration + evidence), Work 70 (execution authority).
- Preconditions: PR #121 merged after Ready-for-review; runtime doc `SKILL_RUNTIME_V0.1.md` limits accepted; rollout-record persistence path agreed.
- Explicit non-goals: no Core restart without change window; no shared MCP tools beyond the two read/append tools; no changes to `execution_host/` authority model.

## Limits

- This handoff does not self-certify any review item; statuses change only with named evidence (reviewer, date, finding).
- Author-provided logs are evidence of execution, not of correctness; only Qw's independent run closes Q1–Q6.


---

## Addendum — follow-up hardening on current PR head (2026-12-16)

The PR now contains 12 commits (6 original scope commits + 6 follow-up commits). The branch is 12 commits ahead of main and 0 behind at the time of this update.

### Changes authored after Xu's preliminary static findings

1. **Journal lock:** replaced mtime-based stale reclaim with atomic lock-directory creation and owner-token release. Age-based reclaim is removed. A crashed process may leave a retained lock; this deliberately fails closed as `LOCKED` and requires explicit operator recovery. This avoids evicting a slow live holder or deleting a successor's lock.
2. **Journal digest:** verification requires exactly one digest marker on the final line; trailing bytes and duplicate digest markers are rejected.
3. **Skill Discovery:** rejects symlinked package directories and symlinked manifest/SKILL files; resolved package paths must remain beneath the resolved skills root.
4. **Rollout persistence:** uses exclusive file creation (`O_EXCL`, and `O_NOFOLLOW` where available); record loading rejects symlink files.
5. **Tests:** updated stale-lock expectations and added tests for final-digest enforcement, symlinked package escape and symlinked rollout record files.
6. **Tool binding:** `bind_file_tools` now limits returned bindings to explicitly declared `tools[].ref`, in addition to `filesystem_scope`; an undeclared append ref is not bound. A regression test was added.

### Current validation state

- These follow-up source and test changes are **AUTHORED / NOT EXECUTED**. No Python runtime was available to execute the patched head in this session.
- Historical 70/70 and 80/80 author logs predate these follow-up changes. They are not evidence that the current 12-commit head passes.
- Qw must run the complete current suite, including `test_skill_discovery_persistence_v01.py`, and record actual test count, interpreter/version, output and exit code. The new tool-binding least-privilege test must be included.
- Qw must also run a multi-process contention check. The existing automated concurrency test uses threads; it is not a substitute for OS-process verification.
- Ka must review the new fail-closed stale-lock behavior, operator recovery procedure, exclusive record creation, symlink handling and digest parser.

### Updated Qw reproduction command

```bash
git fetch origin vibe/skill-manifest-v01-954559
git checkout vibe/skill-manifest-v01-954559
cd work/21/AI-SKILLS/05_TEST
python3 -m unittest -v test_skill_runtime_v01.py test_work_record_filing_skill.py \
    test_skill_manifest_v01.py test_lifecycle_evidence_v02.py \
    test_skill_discovery_persistence_v01.py
```

Record the actual test count and result; do not assume 80/80. All Q items remain NOT VERIFIED until Qw supplies independent evidence. PR remains DRAFT; Phase-3 wiring remains NOT AUTHORIZED.

## Addendum — manifest/discovery/runtime boundary hardening (2026-12-16)

- `discover_skills` now groups valid packages by `skill_id`; all packages in a collision group are rejected with `duplicate_skill_id`. It does not silently choose a package based on directory order.
- `bind_file_tools` now requires both a permitted `filesystem_scope` and an explicitly declared logical tool ref. `read-write` no longer implies that every file tool is bindable; an undeclared `tool://sandbox_append` remains unbound.
- Regression tests were added for a two-package duplicate-ID collision and for an undeclared append tool. Existing read-only scope test remains.
- These edits are AUTHORED / NOT EXECUTED on current head. The historical 70/80 logs predate them. Qw must execute the complete suite including `test_skill_runtime_v01.py` and `test_skill_discovery_persistence_v01.py`; Ka must review the least-privilege binding and collision policy.
- No generic procedure interpreter, live MCP binding, Registry integration, promotion/rollback, or Phase-3 wiring is introduced. PR remains DRAFT; no merge or deployment action taken.


## Addendum — Xu static follow-up review (2026-12-16, head b1539fdb)

Review scope: current PR diff and read-back of `skill_runtime_v01.py`, `skill_discovery_persistence_v01.py`, `validate_skill_manifest_v01.py`, relevant tests, Dashboard and runtime documentation. This is Xu's static review only; it is NOT Ka's security sign-off and NOT Qw's executed test evidence.

### New findings — all NOT VERIFIED

| ID | Finding | Risk / required follow-up |
|---|---|---|
| K11 | Path containment has a check/use race: `resolve_scoped_path()` resolves and checks a pathname, but callers later use `is_file/read_text/open/os.replace` by pathname. Discovery and record loading also validate then reopen paths. A concurrent actor able to mutate the evidence root may swap a checked component for a symlink between check and use. | Potential HIGH if evidence roots are writable by untrusted actors. Static symlink tests do not prove race resistance. Use descriptor-relative/no-follow operations on supported OSes, or explicitly constrain and document the threat model (root and parents are not writable by untrusted actors). Ka must decide. |
| K12 | Executor requires `tools["tool://sandbox_append"]` to exist but does not invoke it; journal writes use local `temp_path.open()` + `os.replace()`. Read-back uses the bound read tool. | Contract mismatch: provider append binding is a presence gate, not the actual write capability. Define/use an explicit atomic journal-write capability, or document the executor as a local filesystem primitive and revise provider-binding claims. Add a regression test for the intended writer path. |
| K13 | If lock directory creation succeeds but creating/writing its `owner` file fails, `JournalFileLock.__enter__` raises `LOCKED` and leaves an owner-less/partial lock directory. | Fail-closed, but recovery procedure and tests must explicitly cover missing/partial owner metadata; preserve the lock as evidence before exact-path manual recovery. |

### Evidence boundary and next actions

- Current PR head: `b1539fdb4e701b8d72f6ada4efad1011a2ef769c`; 42 commits ahead / 0 behind; 27 changed files, all under `work/21/`; OPEN / DRAFT / MERGEABLE.
- No GitHub Actions workflow run was returned for this head. No formal PR reviews or inline review threads were present at this read.
- Historical 70/80 logs predate follow-up edits. Current-head full suite and Qw multi-process contention test remain NOT RUN / NOT VERIFIED.
- Ka review remains NOT VERIFIED. Do not mark K4 PASS from static symlink tests alone; add K11–K13 to security review.
- PR remains DRAFT. No Ready transition, merge, MCP wiring, Registry promotion, or Work 70/Core change.


## Addendum — K12 bound-writer contract correction (2026-12-16)

- **Finding:** the executor required `tool://sandbox_append` to be present but bypassed it and wrote directly using `temp_path.open()` + `os.replace()`.
- **Decision:** keep one explicit physical writer capability. The executor coordinates the journal lock, duplicate detection and verification; the declared `sandbox_append` callback owns the atomic write. The offline adapter implements it by reading existing bytes, writing existing bytes + suffix to a unique same-directory temp file, flushing + `fsync`, then `os.replace()`. The executor performs a separate bound `sandbox_read` read-back.
- **Source changes:** `skill_runtime_v01.py` now invokes the bound append callback; `skill-manifest.json`, `SKILL.md` and `SKILL_RUNTIME_V0.1.md` define the capability semantics.
- **Regression tests authored:** executor must invoke the bound append callback; adapter must preserve existing bytes and return the suffix byte count. Existing simulated `os.replace` failure test now exercises the adapter path.
- **Status:** K12 implementation AUTHORED / NOT EXECUTED. K3 and Q9 remain NOT VERIFIED until Qw runs the current-head suite and Ka reviews the adapter contract. No claim of atomicity/PASS is made from source inspection alone.


## Addendum — K13 ownerless lock recovery (2026-12-16)

- **Finding:** lock-directory creation can succeed while owner-file creation/write fails. Runtime returns `LOCKED` and leaves a lock directory without reliable owner metadata.
- **Decision:** retain fail-closed behavior. Never automatically remove this directory. Recovery must preserve the exact lock directory state, including missing/empty/partial `owner`, establish independently that no writer can resume, then remove only the exact directory and verify journal integrity.
- **Changes authored:** added `test_lock_owner_initialization_failure_retains_ownerless_lock` and `test_lock_owner_partial_write_failure_preserves_partial_metadata`; clarified K2 and recovery instructions in `SKILL_RUNTIME_V0.1.md`; added Q10.
- **Status:** K13/Q10 NOT VERIFIED; test not executed. Ka must approve recovery assumptions and Qw must execute the test on the current head.


## Addendum — K11 filesystem trust model (2026-12-16)

- **Finding:** the adapter resolves and checks path containment, then performs later operations by pathname. This rejects static traversal/symlink escapes but does not eliminate a concurrent symlink/reparse-point swap race.
- **Decision recorded (not security approval):** until OS-specific handle-relative/no-follow operations are implemented, restrict the offline adapter to an operator-controlled workspace whose root, parents and relevant components cannot be modified by untrusted concurrent actors. This is an environmental assumption, not an enforced property.
- **Hard boundary:** do not use this adapter as a security boundary for shared multi-user or hostile-writable directories. Those deployments remain BLOCKED pending stronger implementation and review.
- **Review request:** Ka must decide whether this restricted trust model is acceptable for Work 21's intended offline scope. K11/K4 remain NOT VERIFIED; static symlink tests do not close TOCTOU.


## Addendum — K14 evidence-contract enforcement gap (2026-12-16)

- **Finding:** the bundled `work-record-filing` manifest declares an `evidence-present` verification check and states that entry content already lists concrete evidence references. The runtime does not enforce that contract: it only requires non-empty `verify` when the entry status is `PASS`; it accepts `DONE` with no verification/evidence content; it does not validate an evidence-reference field; and its generic `evidence://journal-readback` marker proves journal read-back only, not the existence or validity of task evidence.
- **Boundary clarification:** runtime outcome `DONE` means journal append + exact read-back + journal-integrity verification succeeded. It is not proof that the underlying Work task is DONE/PASS.
- **Required resolution:** either narrow manifest/spec check wording to journal-record completeness/read-back and explicitly separate task status from runtime write status, or define and enforce a concrete evidence-ref input contract with clear offline-verification limits. Add regression tests for empty evidence under each task status.
- **Status:** K14 / Q11 NOT VERIFIED. Static review only; no Python tests executed on current head. PR comment #7759290492 records the finding. No security sign-off or PASS implied.


## Addendum — K14 evidence contract implementation (2026-12-16)

- **Decision:** enforce declaration of task evidence references without pretending the offline runtime can validate their existence or truth. For task status `DONE`/`PASS`, `entry.evidence_refs` must be a non-empty list of non-empty strings. `PASS` also requires a non-empty verification summary.
- **Status separation:** `ExecutionOutcome.status` is the runtime persistence result (`DONE`, `MISMATCH`, `LOCKED`, etc.); `ExecutionOutcome.task_status` separately carries the caller's task status. Runtime `DONE` is never task acceptance.
- **Evidence separation:** caller-supplied task evidence refs are written into the journal and carried into the rollout draft. `evidence://journal-readback` remains a runtime-only marker and does not prove task evidence validity.
- **Changes authored:** runtime validates evidence-ref shape and non-emptiness for DONE/PASS, writes an `Evidence Refs` journal line, returns task status separately; manifest check renamed from `evidence-present` to `evidence-refs-declared`; Skill instructions and runtime contract updated.
- **Regression tests authored:** DONE with empty refs rejected; PASS with empty refs rejected; blank/malformed refs rejected; runtime DONE vs task PASS explicitly distinguished; journal contains supplied refs.
- **Limits:** references are not dereferenced, authenticated, or proven accessible by this offline runtime. Evidence truth/acceptance remains an independent review responsibility.
- **Status:** K14 implementation AUTHORED / NOT EXECUTED. K14/Q11 remain NOT VERIFIED until Qw executes current-head tests and Ka reviews the evidence boundary.


### K14 follow-up — strict verification-summary type and reference serialization
- Runtime now rejects a non-string `verify` value with `verification_summary_invalid`; PASS requires a non-empty string.
- Journal serializes evidence refs as a compact JSON array, preserving boundaries even if a reference contains commas.
- Added regression test for non-string PASS verification summary.
- AUTHORED / NOT EXECUTED; K14/Q11 remain NOT VERIFIED pending Qw and Ka.


## Addendum — K15 journal line-injection hardening (2026-12-16)

- **Finding:** `format_journal_entry` interpolated caller-controlled heading, identity and text values directly into a line-oriented journal. CR/LF inside a field could inject another `## ` heading or metadata line, corrupting the block structure before digest verification.
- **Correction authored:** heading, run/agent identity, entry time and all rendered text fields now reject CR/LF; identity/work IDs must be non-empty strings; evidence refs reject CR/LF and remain JSON-array encoded.
- **Regression tests authored:** multiline heading, multiline verify field and multiline run ID are rejected before journal write.
- **Status:** K15/Q12 NOT VERIFIED; no current-head test execution. Qw must execute; Ka should review journal parsing/injection boundary.


## Addendum — K16 bound-reader contract mismatch (2026-12-16)

- **Finding:** executor required the declared `tool://sandbox_read` binding but used direct `target.read_text()` for its baseline read. Only the post-append read-back invoked the bound reader. This was a capability-contract bypass analogous to the earlier K12 writer mismatch.
- **Correction authored:** executor now uses the bound reader for both baseline and read-back. Adapter maps read OSError to `journal_read_failed`; baseline read failure returns BLOCKED without write; read-back failure returns MISMATCH and never DONE.
- **Regression tests authored:** reader callback called twice; baseline read failure leaves journal untouched; read-back failure returns MISMATCH.
- **Status:** K16/Q13 NOT VERIFIED; current-head tests not run; Ka/Qw review pending.


## Addendum — K17 persisted record filename/identity binding (2026-12-16)

- **Finding:** `load_rollout_records` accepted any JSON object stored under a `rec-*.json` filename without checking that its embedded `record_id` was valid and matched the filename. A file could therefore be indexed under a different name from its claimed identity.
- **Correction authored:** loader validates the embedded ID against `RECORD_ID` and requires exact filename equality `<record_id>.json`.
- **Regression tests authored:** mismatched filename and invalid embedded ID both fail closed.
- **Status:** K17/Q14 NOT VERIFIED; Qw execution and Ka review pending.
