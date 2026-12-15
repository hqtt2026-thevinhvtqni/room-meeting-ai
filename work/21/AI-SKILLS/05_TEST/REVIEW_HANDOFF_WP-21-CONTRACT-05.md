# Review Handoff — WP-21-CONTRACT-05 (PR #121, DRAFT)

Status: HANDOFF FOR INDEPENDENT REVIEW / ALL REVIEW ITEMS NOT VERIFIED
PR: #121 (`vibe/skill-manifest-v01-954559` → `main`), intentionally kept DRAFT until this gate completes.
Decision reference: `BIEN_BAN_W21.md` → `W21-20261215-DECISION-REVIEW-GATE`.

## Scope under review

Commits `8efcf6e`, `c0f3cdd`, `5a94369`, `e4d5b06` — files under `work/21/AI-SKILLS/03_ARCHITECTURE/`, `05_BUILD/`, `05_TEST/`, `06_EVIDENCE/` only. No changes to `room_hop_mcp/`, `execution_host/`, `core/` (Phase 3 NOT AUTHORIZED).

## Ka — Security review checklist (all NOT VERIFIED)

| # | Item | Where | Status | Finding |
|---|---|---|---|---|
| K1 | Lock exclusivity: `O_CREAT\|O_EXCL` semantics, TOCTOU on stale reclaim | `skill_runtime_v01.py` → `JournalFileLock` | NOT VERIFIED | |
| K2 | Stale-lock policy: mtime-based reclaim cannot detect a slow live holder; window = `stale_lock_seconds` | `JournalFileLock._lock_is_stale` | NOT VERIFIED | |
| K3 | Atomic append: temp+fsync+`os.replace` in same directory; failure cleanup; no partial state | executor write block | NOT VERIFIED | |
| K4 | Path containment: `resolve_scoped_path` — absolute, `..`, symlink escape | `resolve_scoped_path`, `bind_file_tools` | NOT VERIFIED | |
| K5 | Idempotency: `run_id` uniqueness scan under lock; retry cannot duplicate or overwrite | executor | NOT VERIFIED | |
| K6 | Digest integrity: SHA-256 over block without digest line; tamper detection | `format_journal_entry`, `verify_journal` | NOT VERIFIED | |
| K7 | Authority boundary: `authority.grants_execution` const false; draft rollout records never executed | schema + `draft_rollout_record` | NOT VERIFIED | |
| K8 | No scope creep: diff touches only Work 21 files | PR diff | NOT VERIFIED | |

Ka rule: any unresolved CRITICAL/HIGH finding blocks Ready-for-review.

## Qw — Independent QE reproduction (all NOT VERIFIED)

Environment: Python 3.12, `jsonschema>=4.23,<5` optional (tests skip schema-only checks without it; log below used 4.26).

```bash
git fetch origin vibe/skill-manifest-v01-954559
git checkout vibe/skill-manifest-v01-954559
cd work/21/AI-SKILLS/05_TEST
python3 -m unittest -v test_skill_runtime_v01.py test_work_record_filing_skill.py \
    test_skill_manifest_v01.py test_lifecycle_evidence_v02.py
# Expected: 70 tests, OK, exit 0
```

Checklist:

| # | Item | Expected evidence | Status |
|---|---|---|---|
| Q1 | Reproduce 70/70 on an independent checkout | own run log | NOT VERIFIED |
| Q2 | Compare against author log `06_EVIDENCE/WP-21-CONTRACT-05_RUNTIME_TESTS_LOG_20261215.md` | match (counts, OK, exit 0) | NOT VERIFIED |
| Q3 | Error-path behavior: `LOCKED` (hold lock, timeout), `FAILED` (simulated crash), `MISMATCH` (tampered read-back / tampered journal) | statuses match spec, never `DONE` | NOT VERIFIED |
| Q4 | Idempotency: same `run_id` twice → 1 entry; distinct run_ids → 2 entries | journal counts | NOT VERIFIED |
| Q5 | Traversal/symlink rejections incl. symlinked directory pointing outside root | `path_escape_rejected` | NOT VERIFIED |
| Q6 | Multi-process spot check (two OS processes contending the same journal) | one succeeds, other retries/`LOCKED`; no interleaving | NOT VERIFIED |

Note: Q6 (multi-process) is beyond the automated thread tests and is exactly the area the runtime doc flags for wiring-time verification.

## Verdict aggregation (Xu)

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
