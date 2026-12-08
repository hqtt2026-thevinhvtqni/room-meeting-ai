# NHẬT KÝ THI CÔNG WORK 103 / WORK 103 EXECUTION LOG
- **STT / Document ID:** DOC-035
- **Priority:** P0
- **Read order:** 5
- **Depends on:** DOC-001; DOC-055
- **Status:** ACTIVE — CANONICAL JOURNAL
- **Version / Updated:** 1.0 / 2026-11-08
- **Authority:** Vinh
- **Coordinator:** Xu / AI-01

> Append-only chronological journal. Historical entries are not rewritten; corrections are added as new entries with links.

## LOG-W103-20261108-001 — Work 70 standardization baseline
- **Time:** 2026-11-08 16:28 UTC+07
- **Scope:** GitHub branch work/103-rag-retrieval-capability; Work 70 standard references on main.
- **Method:** Read GitHub directory trees for Work 70 00_ROOT and Work 103; read Work 70 DOC-001, DOC-004, DOC-033, DOC-056; read Work 103 manifest, minutes, plan and legacy meeting journal.
- **Findings:** Work 103 uses a prototype layout (00_CORPUS, 00_ROOT, 02_EXTENSION, 03_ARCHITECTURE, 04_CODE, 05_TEST, 06_EVIDENCE) and root-level BIEN_BAN.md, KE_HOACH_THI_CONG_XU.md, NHAT_KY_HOP_THI_CONG.md. It lacks the Work 70 lifecycle tree, single DOC-prefixed register, canonical top-level EVIDENCE index, Work Package register and dashboard. Work 70 requires one canonical path per document, no silent moves/deletes, 05_BUILD as mapping layer, top-level EVIDENCE as cross-phase index, 00_ROOT execution journal and read-only DASHBOARD.
- **Action:** Established Work 103 DOC-001 manifest, DOC-055 sole document register, DOC-056 standardization plan, DOC-057 evidence register and this DOC-035 canonical execution log. Preserved all existing technical paths and historical evidence.
- **Evidence:** Commit SHA is recorded by GitHub create-file results in this standardization operation; exact readback and final head verification are required before batch closure.
- **Status:** DONE for initial governance baseline creation; NOT VERIFIED for full structural migration, dashboard, CI regression and independent QE.
- **Blockers:** Batch 1 migration of official records; lifecycle folders/WP mapping; audit 06_EVIDENCE consumers before path migration; dashboard not yet built.
- **Next:** Read back all newly created files; continue batch 1 by promoting official records without deleting legacy sources; then validate CI and links.

## LOG-W103-20261108-002 — GitHub readback of governance baseline
- **Time:** 2026-11-08 16:30 UTC+07
- **Method:** Re-fetched all five newly created canonical records from the exact Work 103 branch.
- **Readback:** DOC-001, DOC-055, DOC-056, DOC-057 and DOC-035 all returned valid Markdown content with non-empty blob SHA.
- **Branch head:** 2515194a83c008611753d80bb792ebadecf69877 at the time of readback.
- **Result:** PASS for file creation/readback only.
- **Not covered:** CI after these commits, document-link integrity, old-path pointer migration, full lifecycle folder migration, WP register, dashboard, independent QE and runtime integration.
- **Status:** PARTIAL — governance baseline exists; standardization overall remains IN_PROGRESS / NOT PASS.
- **Next:** Continue Batch 1; after official-record migration run link and CI checks, then record exact results.

## ARCHIVED SOURCE ENTRIES — NHAT_KY_HOP_THI_CONG.md (2026-10-26)

### W103-SYNC-01 — Xu / AI-01
- **Thời điểm:** 2026-10-26, UTC+07:00
- **Lý do:** Chuyển tài sản đã có trong Sandbox thành hồ sơ branch có thể kiểm tra.
- **Hành động:** Đọc Sandbox manifest, architecture, retrieval source, unit tests, acceptance plan và initial evidence bằng Sandbox MCP read-probe; đồng bộ các tệp đó vào branch GitHub work/103-rag-retrieval-capability.
- **Kết quả:** GitHub Contents API trả về commit cho từng file; branch có code, tests và hồ sơ kiến trúc. Không tuyên bố unit tests đã chạy chỉ từ việc file tồn tại.
- **Trạng thái lịch sử:** DONE cho đồng bộ file; CHƯA XÁC MINH cho test runtime và tích hợp.
- **Bằng chứng lịch sử:** Các commit 07a568de, 32b9e62d, aab0433b, 8f19685b, f869fda4, 5da8ddaa.
- **Phụ trách tiếp theo tại thời điểm đó:** Qc chạy unit tests; Qw rà soát eval/test; Cla đối soát ranh giới Core/MCP.

### Hiệu đính tính trung thực từ nhật ký nguồn
Các commit d7f1963 và 4f83c5b được tạo trong một môi trường shell riêng theo log người dùng cung cấp, nhưng không tồn tại trên GitHub branch khi đối chiếu qua GitHub API tại thời điểm kiểm tra. Vì vậy không ghi chúng là commit đã đồng bộ. Các số MRR/Hit@3/Exact-pass trong log đó chưa được xem là bằng chứng GitHub/production; cần tái chạy từ đúng source/commit và lưu artifact vào branch trước khi nghiệm thu baseline.

## LOG-W103-20261108-003 — Promote official records and preserve legacy history
- **Time:** 2026-11-08 16:34 UTC+07
- **Scope:** Manifest, minutes, plan and execution journal.
- **Actions:** Created canonical DOC-034 minutes and DOC-045 roadmap; converted WORK_MANIFEST.md, BIEN_BAN.md, KE_HOACH_THI_CONG_XU.md and NHAT_KY_HOP_THI_CONG.md to compatibility pointers; preserved the original 2026-10-26 journal entry and correction in DOC-035; updated DOC-001 and DOC-055.
- **Evidence:** Canonical documents were created on the Work 103 branch; exact blob readback and branch-head confirmation are pending the final verification pass.
- **Status:** DONE for canonical promotion and historical preservation; NOT VERIFIED for inbound links, CI regression and independent QE.
- **Next:** Run link/reference audit and CI; then continue lifecycle folders, Work Package mapping and dashboard.

## LOG-W103-20261108-004 — CI regression after standardization commits
- **Time:** 2026-11-08 16:35 UTC+07
- **Run:** 42467546737 (run #85), head f56f86cb9c8ba2be8be990d8cebdb0a1068f0daa.
- **Method:** Retrieved workflow jobs and decoded logs for Python 3.11 and Python 3.12.
- **Result:** Both jobs FAILED at step "Manifest V4 + Ka V3 corpus-aligned evaluation (independent gate)". The independent evaluation reported no_answer_accuracy=0.300 below baseline floor 0.8. Syntax compile, unit tests, evidence-support Gate B and existing labeled retrieval evaluation step succeeded. Controlled retrieval experiment and artifact upload were skipped because the independent gate failed.
- **Additional log warning:** Post-checkout cleanup reported "No url found for submodule path 'room-meeting-ai' in .gitmodules" with exit 128; this is a separate cleanup warning, not the failing evaluation step. Preserve as an open CI cleanup issue.
- **Interpretation:** The failure is not evidence that the new document structure caused the regression; the failing step evaluates the existing corpus/evaluation data path. Root cause needs investigation before any code/data change.
- **Status:** FAIL for this CI run; standardization remains IN_PROGRESS / NOT PASS.
- **Next:** Trace Manifest V4, Ka V3 labels/corpus alignment and the exact failing no-answer cases. Do not weaken the gate, change min_score or promote hybrid to force green CI.

## LOG-W103-20261108-005 — Evidence-Support Stage: Contract V3 + Gate A dataset + Gate B build (Vibe)
- **Time:** 2026-11-08 17:35 UTC+07
- **Actor:** Vibe (GLM 5.3 via Vibe Work agent), under explicit build and journaling authorization from Vinh in the Work 103 coordination conversation.
- **Scope:** Evidence-support stage only (Sandbox prototype). No Core :8000, MCP :8020, dashboard or immutable changes; labels V3, fixture freezes, baseline thresholds, Qw V5, rag_retrieval.py and rag_eval.py untouched.
- **Background read:** KA_EVIDENCE_SUPPORT_STAGE_DESIGN_PROPOSAL_V2_20261029.md and the V2 technical pre-review (BLOCKED with gaps B1-B6) were read in full before building; the build follows exactly the contract-completion path those documents prescribe.
- **Actions:**
  1. Authored 03_ARCHITECTURE/EVIDENCE_SUPPORT_STAGE_CONTRACT_V3.md closing B1-B6: T4a/T4b deterministic split (B1); frozen request/response schema with 9 reason codes and locked precedence provenance -> absence -> negation -> conflict -> support -> insufficient (B2); fact-identity/scope/value-conflict rules, fail-closed, no implicit authority policy (B3); metamorphic score-independence protocol (B4); adjudication protocol (B5); coverage matrix enforced structurally by the runner (B6).
  2. Authored 05_TEST/EVIDENCE_SUPPORT_DECISION_SET_V1.json (Gate A dataset, separate from labels V3): 11 gate-counted rows (T1-T7 including the T4a/T4b split, C_SUPPORTED, C_NO_CANDIDATES, C_SCOPED_DIFFERENCE) plus 2 pending non-gate-counted rows for the borderline cases Q008/Q037 required by V2 section 6.
  3. Implemented 04_CODE/rag_evidence_support.py: five-state deterministic decision engine; the retrieval score is accepted for candidate ordering but never read in the decision path; strict schema validation with structural coverage checks; per-case gate runner (exit 1 on any row mismatch or coverage gap, no aggregate hiding).
  4. Added 05_TEST/test_rag_evidence_support.py: 34 tests including the B4 metamorphic battery (score perturbation/reorder/removal invariance plus span-text sensitivity), provenance fail-closed cases and schema-rejection mutations.
  5. Extended .github/workflows/work-103-rag-ci.yml: py_compile and a third unit suite now include the new files; a dedicated Gate B step runs BEFORE the known-failing corpus-aligned gate so its verdict is observable; no existing step weakened, reordered or removed.
  6. Authored 06_EVIDENCE/VIBE_103_EVIDENCE_SUPPORT_GATEA_GATEB_20261108.md with the full build and CI history.
- **Method note (honesty):** the build environment executed TypeScript, not Python; the decision algorithm and all 13 dataset rows were ported to TypeScript and executed first (11/11 expected decisions and reason codes reproduced; metamorphic battery: zero decision changes) before writing the Python. CI is the binding verification: two real defects were found and fixed through CI, not through simulation.
- **Execution history:**
  - Commit b2bc262 (initial build), run 42467238385: 2 defects, 32/34 tests passing: (a) compile_pattern let re.error escape instead of a controlled ValueError; (b) one self-authored mutation test removed both the requirement and its coverage, so nothing was rejected.
  - Commit bf7a741 (temporary annotation diagnostic, reverted in the fix commit): surfaced exact tracebacks via CI annotations because admin log download was unavailable.
  - Commit 3512690 (fix + diagnostic revert), run 42467375198: py_compile, all three unit suites (retrieval + eval + the new 34-test evidence-support suite), the Gate B decision-set step (11/11 rows) and the EVAL_V2 baseline gate PASS on Python 3.11 AND 3.12; the Manifest V4 + Ka V3 corpus-aligned gate FAILED as before (no_answer_accuracy=0.300 vs floor 0.8) and is preserved unchanged.
  - Commit eee3668: execution evidence recorded in 06_EVIDENCE.
- **Cross-reference:** LOG-W103-20261108-004 (Xu) independently observed Gate B succeeding in run 42467546737; consistent with this entry.
- **Status:** DONE for Contract V3 + Gate A dataset + Gate B implementation/tests/CI. Gate A independent adjudication OPEN; Gate C NOT BUILT (deliberate: circular before adjudication); Gate D OPEN; E2E MCP :8020 -> Core :8000 CLOSED. No release claim.
- **DEBTS (ghi nợ) — for Xu / Ka to read and continue:**
  - DEBT-ES-01 (Ka, HIGH): independent architecture review of EVIDENCE_SUPPORT_STAGE_CONTRACT_V3.md. The reviewer must not be the V2/V3 author (V2 review section 4 boundary applies).
  - DEBT-ES-02 (Ka): independent adjudication of every EVIDENCE_SUPPORT_DECISION_SET_V1.json row, especially pending Q008/Q037; freeze with SHA-256 per the B5 protocol. Gate A stays BLOCKED for release use until done. CI green on this dataset is build evidence only, not adjudication.
  - DEBT-ES-03 (Xu): after DEBT-ES-02, design/approve Gate C (corpus-aligned five-state evaluation over the V3 query set). Do not build it before adjudication.
  - DEBT-ES-04 (Xu): separately recorded integration decision for MCP :8020 -> Core :8000. E2E stays CLOSED until offline gates pass.
  - DEBT-ES-05 (Xu): DOC-055/DOC-057 mapping of the four new artifacts (contract under the architecture mapping; implementation and tests under TECH-003/004; dataset under TECH-004; evidence report already EVD-005). This commit appends EVD-008 (Gate A/B CI runs) to DOC-057.
  - DEBT-ES-06 (Ka/Qw, pre-existing, restated): the lexical no-answer leaks Q008/Q035/Q010 in the retrieval baseline remain the open retrieval-side limitation; the evidence-support stage is the separately scoped remediation path, not a retrieval fix. QUERY_EXPANSIONS in rag_retrieval.py remains a flagged overfitting risk for generalization.
- **Next:** Ka picks up DEBT-ES-01 and DEBT-ES-02; Xu sequences DEBT-ES-03/04/05 and continues the standardization batches (DOC-056). Record outcomes as new DOC-035 entries with run IDs and commit SHAs.

## LOG-W103-20261109-001 — Gate C seed: corpus-aligned two-stage diagnostic (report-only, full 50-query coverage) (Vibe)
- **Time:** 2026-11-09 10:10 UTC+07
- **Actor:** Vibe (GLM 5.3 via Vibe Work agent). Standing authorization recorded from Vinh (2026-11-08): full build authority to continue proactively, report when coordination is needed; Xu's standardization work confirmed as the governance baseline.
- **Scope:** Evidence-support corpus diagnostic only (Sandbox prototype, REPORT-ONLY). Labels V3, fixture freezes, thresholds, Qw V5, rag_retrieval.py, rag_eval.py and all existing gates untouched. No release or gate-adjudication claim.
- **Actions:**
  1. Built (commits 910316f4, bdbcffcb, 2026-11-09): 04_CODE/rag_evidence_support_corpus_eval.py — runs the real RetrievalIndex at the fixture operating point, feeds spans to assess_support, reports five-state decision + diagnostic category per query; exit 0 on outcomes, exit 1 only on validation errors. 05_TEST/EVIDENCE_SUPPORT_FACT_SPECS_V1.json (22 rows, AUTHORED_PENDING_INDEPENDENT_ADJUDICATION). 05_TEST/test_rag_evidence_support_corpus_eval.py. CI step placed before the baseline and independent gates.
  2. Extended coverage to ALL 50 queries: 05_TEST/EVIDENCE_SUPPORT_FACT_SPECS_V2.json (V1 rows unchanged + 28 answerable rows). CI now runs both spec sets.
  3. Fixed a taxonomy defect found by CI (run #92, 42552053676): CONFLICTING_EVIDENCE on an answerable query is a distinct ideal-mismatch, NOT an abstention; ABSTAIN_FAMILY corrected to (EXPLICITLY_UNSPECIFIED, INSUFFICIENT_EVIDENCE).
  4. Limited per-row CI annotations to non-MATCH rows (GitHub caps annotations ~10 notices per check run) so both V1/V2 summaries surface.
  5. Authored 06_EVIDENCE/VIBE_103_GATE_C_SEED_CORPUS_DIAGNOSTIC_20261109.md with full build/CI history.
- **Method note (honesty):** the build environment executed TypeScript, not Python. The whole two-stage pipeline (chunking, BM25-lite, assess_support precedence) was ported to TypeScript and run over all 50 queries BEFORE writing the Python; the simulation predicted 49 MATCH / 1 CONTRADICTION_MISSED, and CI reproduced the identical summary. CI is the binding verification.
- **CI-verified results (run 42559810631, head e66d3716; run 42559743132, head d9635f4a equivalent):**
  - Specs V2 (50 rows): specs=50 match=49 no_answer_leak=0 false_abstention=0 contradiction_missed=1 mismatch_other=0.
  - Specs V1 (22 rows): specs=22 match=21 no_answer_leak=0 false_abstention=0 contradiction_missed=1 mismatch_other=0.
  - All 10 adjudicated no-answer queries resolve with ZERO affirmative leaks behind unchanged lexical retrieval (2 EXPLICITLY_UNSPECIFIED via scoped absence, 5 fail-closed NO_ADEQUATE_SUPPORT, 3 NO_CANDIDATES). This is the seeded remediation path for the failing independent gate (no_answer_accuracy=0.300 vs 0.8), which remains UNCHANGED and still fails.
  - 39/40 answerable queries reach their authored ideal decision; the single miss Q040 is a RETRIEVAL miss (zero candidates above min_score 0.35 — the negating span is never seen by the support stage), not a support-stage defect.
  - Citation-source divergence on Q037/Q045 (duplicate-content sources) is recorded; the harness scores decisions only.
- **Status:** DONE for the Gate C seed diagnostic (report-only). Gate A adjudication OPEN (DEBT-ES-02); Gate C design still BLOCKED until adjudication (DEBT-ES-03); E2E MCP :8020 -> Core :8000 CLOSED. No release claim.
- **DEBTS (ghi nợ):**
  - DEBT-ES-07 (Ka): independent adjudication of all 50 rows of EVIDENCE_SUPPORT_FACT_SPECS_V2.json (extends the DEBT-ES-02 scope to the corpus diagnostic), freeze with SHA-256 per B5. The 49/50 MATCH result is build evidence only, NOT adjudication.
  - DEBT-ES-08 (Xu): candidate Gate C metric — citation-source alignment (duplicate-content corpus: Q037/Q045 cite RAG_RETRIEVAL_ARCHITECTURE.md while the fixture expects architecture.md). Fold into Gate C design after adjudication.
  - DEBT-ES-06 (Ka/Qw, extended): Q040 joins the retrieval-side leak/miss list (zero candidates at the operating threshold). QUERY_EXPANSIONS overfit risk unchanged.
- **Next:** Ka picks up DEBT-ES-01/02/07; Xu sequences DEBT-ES-03/08 and registers the new artifacts in DOC-055/DOC-057 (DEBT-ES-05). Vibe continues building only under Vinh's standing authorization and does not self-adjudicate.

## LOG-W103-20261109-002 — Corpus diagnostic v2 metrics: citation-source alignment + relaxed-threshold retrieval probe (Vibe)
- **Time:** 2026-11-09 (session timestamp, UTC+07)
- **Actor:** Vibe (GLM 5.3 via Vibe Work agent), under Vinh's standing full-build authorization (2026-11-08).
- **Scope:** Harness upgrade of 04_CODE/rag_evidence_support_corpus_eval.py only (REPORT-ONLY). Labels V3, fixture freezes, thresholds, rag_retrieval.py, rag_eval.py and all existing gates untouched. No release or gate-adjudication claim.
- **Actions:** Upgraded the harness (commit c14939a4eab69a6995fc6289cabc30042eab2014) to measure per-answerable-row citation_aligned against fixture-declared expected sources, plus a relaxed-threshold retrieval probe (RELAXED_PROBE_TOP_K=10) reporting relaxed_best for the expected-source span; extended the corpus-eval unit tests; CI annotations extended with cited/expected/aligned/top1/relaxed_best fields.
- **CI-verified results (run #96, workflow "Work 103 RAG Retrieval CI", head c14939a4eab69a6995fc6289cabc30042eab2014):**
  - V2 (50 rows): specs=50 match=49 no_answer_leak=0 false_abstention=0 contradiction_missed=1 mismatch_other=0 citation_misaligned=2 expected_source_missed=2
  - V1 (22 rows): specs=22 match=21 no_answer_leak=0 false_abstention=0 contradiction_missed=1 mismatch_other=0 citation_misaligned=0 expected_source_missed=1
  - Rows: Q037/Q045 citation_misaligned (cited 03_ARCHITECTURE/RAG_RETRIEVAL_ARCHITECTURE.md vs expected 00_CORPUS/architecture.md; top1 1.0 / 0.725207; Q037 relaxed_best 0.353077). Q040 contradiction_missed with zero operating-point candidates; expected 00_CORPUS/security.md; relaxed_best 0.19145 (vs min_score 0.35) — retrieval-side miss, DEBT-ES-06.
  - Unit suites (incl. corpus-eval tests) PASS: the only check error annotation is the preserved independent-gate failure (no_answer_accuracy=0.300 vs 0.8), unchanged. Post-checkout exit-128 cleanup warning unchanged (open CI cleanup issue from LOG-W103-20261108-004).
- **Verification note (honesty):** the anonymous api.github.com quota was exhausted from the build environment's shared IP, so the numeric Actions run ID of run #96 could not be recorded this session; run number (#96) + commit SHA are the binding references, read from the commit-checks page annotations.
- **Status:** DONE for the v2 metrics upgrade (report-only). AUTHORED_PENDING_INDEPENDENT_ADJUDICATION. Gate A adjudication OPEN (DEBT-ES-02/07); Gate C design BLOCKED pending adjudication (DEBT-ES-03); E2E MCP :8020 -> Core :8000 CLOSED. No release claim.
- **DEBTS (ghi nợ):** DEBT-ES-07 (Ka, extended): adjudicate the 50 V2 rows now including expected-source/citation-alignment fields; DEBT-ES-08 (Xu, unchanged): fold citation alignment into Gate C design; DEBT-ES-06 (Ka/Qw, unchanged): Q040 relaxed_best 0.19145 quantifies the retrieval-side miss.
- **Next:** Ka picks up DEBT-ES-07; Xu sequences DEBT-ES-03/08. Vibe does not self-adjudicate.

## LOG-W103-20261109-003 — Retrieval-miss root-cause analysis, diagnostic v3 (report-only) (Vibe)
- **Time:** 2026-11-09 (session timestamp, UTC+07)
- **Actor:** Vibe (GLM 5.3 via Vibe Work agent), under Vinh's standing full-build authorization (2026-11-08, reaffirmed 2026-11-09 "Tự quyết đi").
- **Scope:** REPORT-ONLY analysis document. Labels V3, fixture freezes, thresholds, rag_retrieval.py, rag_eval.py and all existing gates untouched. No release or gate-adjudication claim.
- **Actions:** Authored 06_EVIDENCE/VIBE_103_RETRIEVAL_MISS_ROOT_CAUSE_20261109.md: TS port of the exact retrieval pipeline validated against CI anchors (Q040 0.191450, Q037 0.353077, gate 0.300=3/10, Q008 0.990402); decomposed Q040 (rank-1 span rejected by threshold; 6/12 zero-df query terms inflate the IDF denominator ~3x; only lexical bridge is a 0.75-weight expansion alias); counterfactual matrix over all 50 queries: any denominator normalization recovering Q040 re-opens ALL 10 no-answer leaks (0/10 abstain, Q030 gibberish at 0.794); Q037/Q045 proven ranking problems (duplicate-content source crowds top-5), insensitive to normalization — DEBT-ES-08 material; Q008 leak 0.990402 > nearly all answerable scores quantifies why single-threshold retrieval cannot separate no-answer.
- **CI binding note:** numbers produced by the validated TS port; CI remains the binding verification for any future change. This commit is docs-only; no CI behaviour change is claimed or inferred from file existence.
- **Status:** DONE for root-cause analysis (report-only). Gate A adjudication OPEN (DEBT-ES-02/07); Gate C design BLOCKED pending adjudication (DEBT-ES-03); E2E MCP :8020 -> Core :8000 CLOSED. No release claim.
- **DEBTS (ghi nợ):** DEBT-ES-06 (Ka/Qw, enriched): remediation options now carry a quantified tradeoff matrix (corpus-side span vs per-class threshold; global normalization NOT viable). DEBT-ES-08 (Xu, enriched): citation misalignment proven to be duplicate-content ranking, measurable now. DEBT-ES-07 (Ka, unchanged).
- **Next:** Ka picks up DEBT-ES-01/02/06/07; Xu sequences DEBT-ES-03/08. Vibe does not self-adjudicate.

## LOG-W103-20261109-004 — Batch 5: DASHBOARD creation (DOC-058) + DEBT-ES-05 artifact registration (Vibe)
- **Time:** 2026-11-09 (session timestamp, UTC+07)
- **Actor:** Vibe (GLM 5.3 via Vibe Work agent), under Vinh's standing full-build authorization (2026-11-08, reaffirmed 2026-11-09).
- **Scope:** Governance/docs only. No source, tests, thresholds, fixtures, labels, CI workflow or gates changed. This commit is docs-only; no CI behaviour change is claimed or inferred from file existence.
- **Actions:**
  1. Created DASHBOARD/DOC-058_DASHBOARD_WORK-103-EXECUTION.md — read-only Work execution dashboard (Batch 5 of DOC-056). Every displayed value is a projection from canonical records (DOC-001/DOC-055/DOC-056/DOC-057/DOC-035) with evidence references (EVD-001..EVD-011, CI run IDs, commit SHAs); no mock values; the dashboard explicitly states it claims no gate PASS.
  2. Updated DOC-055 to v1.1: registered DOC-058 and DASH-001 (CREATED / NOT_VERIFIED); added the "Detailed artifact mapping — DEBT-ES-05 closure (2026-11-09)" table registering all evidence-support artifacts (contract under TECH-002; implementations under TECH-003; datasets and test suites under TECH-004; Vibe reports indexed under EVD-005/008/009/010/011). DEBT-ES-05 is closed by this registration, pending Xu's confirmation.
  3. Updated DOC-056 to v1.1: Batch 5 NOT_STARTED → IN_PROGRESS with a progress note; batch exit evidence (schema validation, live source readback, browser verification) remains required.
  4. Appended this journal entry to DOC-035 (append-only; no historical entry rewritten).
- **Evidence:** Single commit on work/103-rag-retrieval-capability; commit SHA returned by the GitHub push operation of this session; exact readback of all four files pending and required before Batch 5 closure.
- **Status:** DONE for authoring and registration. Batch 5 IN_PROGRESS / NOT VERIFIED. Standardization overall remains IN_PROGRESS / NOT PASS. Gate A adjudication OPEN (DEBT-ES-02/07); Gate C design BLOCKED (DEBT-ES-03/08); E2E MCP :8020 -> Core :8000 CLOSED (DEBT-ES-04); Integration BLOCKED; Release NOT PASS. No release or gate-adjudication claim.
- **DEBTS (ghi nợ):** DEBT-ES-05 CLOSED pending Xu confirmation. All other debts unchanged: DEBT-ES-01/02/07 (Ka — adjudication), DEBT-ES-06 (Ka/Qw — retrieval-side misses), DEBT-ES-03/04/08 (Xu).
- **Next:** (1) Readback verification of DOC-058/055/056/035 at the new head. (2) Xu confirms DEBT-ES-05 closure and schedules Batch 5 verification. (3) Ka adjudication (DEBT-ES-01/02/07) remains the critical path. Vibe continues building only under Vinh's standing authorization and does not self-adjudicate.

## LOG-W103-20261109-005 — Readback verification of the Batch 5 commit (Vibe)
- **Time:** 2026-11-09 (session timestamp, UTC+07)
- **Actor:** Vibe (GLM 5.3 via Vibe Work agent), under Vinh's standing full-build authorization.
- **Commit recorded:** c8547d8651350adecb072e54cf7d668c4ee34ae9 — "Work 103 Batch 5: create DOC-058 read-only dashboard; DEBT-ES-05 artifact registration in DOC-055; DOC-056 batch 5 IN_PROGRESS; DOC-035 LOG-W103-20261109-004 (docs-only)". 4 files: DASHBOARD/DOC-058_DASHBOARD_WORK-103-EXECUTION.md (new), DOC-055 (v1.1), DOC-056 (v1.1), DOC-035 (+LOG-004).
- **Readback method:** Re-fetched all four files from the branch at head c8547d8 via the GitHub API and verified content markers.
- **Readback results:** PASS (readback only):
  - DOC-058 present with "READ-ONLY PROJECTION" and the preserved independent-gate value no_answer_accuracy=0.300.
  - DOC-055 v1.1 present: "1.1 / 2026-11-09", DOC-058 row, "DEBT-ES-05 closure" mapping table, canonical path DOC-001_BAN-TUYEN-NGON_WORK-MANIFEST.md correct.
  - DOC-056 v1.1 present: header "BATCH 5 IN PROGRESS" and "Batch 5 progress note — 2026-11-09".
  - DOC-035 present: LOG-W103-20261108-001 through LOG-W103-20261109-004 all present; historical entries unchanged (append-only preserved).
- **Status:** Readback DONE for file creation/content. Batch 5 remains IN_PROGRESS / NOT VERIFIED — schema validation, live source projection checks and browser verification are still required before batch closure. Standardization overall remains IN_PROGRESS / NOT PASS. All gate statuses unchanged: Gate A adjudication OPEN (DEBT-ES-02/07); Gate C design BLOCKED (DEBT-ES-03/08); independent gate FAIL preserved (no_answer_accuracy=0.300 vs 0.8); Integration BLOCKED; Release NOT PASS.
- **Note (honesty):** This is a docs-only commit; CI behaviour change is neither claimed nor inferred. The CI run for c8547d8 has not yet been observed this session and is not claimed PASS.
- **Next:** Xu schedules Batch 5 verification and confirms DEBT-ES-05 closure; Ka adjudication (DEBT-ES-01/02/07) remains the critical path. Vibe does not self-adjudicate.

## LOG-W103-20261109-006 — CI observation (Batch 5 head) + Batch 5 schema/projection verification (Vibe)
- **Time:** 2026-11-09 (session timestamp, UTC+07)
- **Actor:** Vibe (GLM 5.3 via Vibe Work agent), under Vinh's standing full-build authorization.
- **Scope:** Verification only (docs-only follow-up to LOG-W103-20261109-004/005). No source, tests, thresholds, fixtures, labels, CI workflow or gates changed. No gate-adjudication claim.
- **CI observation (closes the honesty note of LOG-005):** the CI run for the Batch 5 head was observed via the commit-checks page. At head c4fc5010f540badb793a0bde06d24cf37e226e2d (which contains c8547d8): annotations = 1 error (the preserved independent Manifest V4 + Ka V3 corpus-aligned gate, exit 1, no_answer_accuracy=0.300 vs 0.8), 2 runner-deprecation warnings, the unchanged post-checkout exit-128 cleanup warning, and 7 notices whose V1/V2 corpus-diagnostic summaries are IDENTICAL to run #96 (V2: specs=50 match=49 no_answer_leak=0 false_abstention=0 contradiction_missed=1 citation_misaligned=2 expected_source_missed=2; V1: specs=22 match=21 contradiction_missed=1). Unit suites (incl. corpus-eval) show NO failure annotations on Python 3.11 and 3.12. Numeric Actions run IDs remain unrecordable this session (anonymous api.github.com quota exhausted from the build environment's shared IP); commit SHA + run content are the binding references.
- **Batch 5 verification results (schema validation + live source projection checks):**
  - Schema validation PASS: DOC-058 header carries the canonical field set (STT/Document ID, Priority, Read order 6, Depends on DOC-001/055/056/057/035, Status ACTIVE — READ-ONLY PROJECTION, Version 1.0/2026-11-09, Authority Vinh, Owner Xu/AI-01), consistent with DOC-055 registration and the read order DOC-001(1) → DOC-055(2) → DOC-056(3) → DOC-057(4) → DOC-035(5) → DOC-058(6).
  - Live source projection checks PASS, section by section, against sources fetched live at head c4fc501: §1 identity/boundaries match DOC-001 (Work 103, product, repo/branch, Vinh, Xu/AI-01, Work 70 G0–G9, Core :8000 single source of truth); §2 gate statuses match EVD-007/008/009/010 and DOC-035 (Gate B 11/11 run 42467375198 head 3512690; Gate A OPEN; independent gate FAIL 0.300 preserved; E2E CLOSED; Integration BLOCKED; Release NOT PASS); §3 metrics match EVD-010/EVD-011 exactly (incl. Q040 relaxed_best 0.19145, Q037 0.353077); §4 batch statuses match DOC-056 §3 exactly (0 DONE; 1 and 5 IN_PROGRESS; 2/3/4/6 NOT_STARTED); §5 debt table matches DOC-035 (DEBT-ES-01..08; DEBT-ES-05 closed pending Xu confirmation); §6 evidence index matches DOC-057 (EVD-001..EVD-011 all present).
  - No mock values found; the dashboard's no-gate-PASS disclaimer is present.
- **Remaining for Batch 5 closure:** browser verification (rendering of DOC-058) was NOT performed in this environment (no browser available) and remains required per DOC-056 Batch 5 exit evidence. Batch 5 stays IN_PROGRESS / NOT VERIFIED pending that step and Xu's confirmation of DEBT-ES-05 closure.
- **Status:** DONE for CI observation + schema/projection verification. All gate statuses unchanged: Gate A adjudication OPEN (DEBT-ES-02/07); Gate C design BLOCKED (DEBT-ES-03/08); independent gate FAIL preserved (0.300 vs 0.8); Integration BLOCKED; Release NOT PASS.
- **Next:** Xu performs/accepts browser verification of DOC-058 and confirms DEBT-ES-05 closure; Ka adjudication (DEBT-ES-01/02/07) remains the critical path. Vibe does not self-adjudicate.

## LOG-W103-20261109-007 — Standing instruction "xây tiếp, không chờ"; debts DEBT-ES-09/10; Batch 2 prep DOC-059 (Vibe)
- **Time:** 2026-11-09 (session timestamp, UTC+07)
- **Actor:** Vibe (GLM 5.3 via Vibe Work agent), under Vinh's standing full-build authorization. **New standing instruction (Vinh, 2026-11-09):** các mục chưa được xác nhận được GHI NỢ và Vibe XÂY TIẾP, không chờ, không đợi xác nhận.
- **Debts recorded for unconfirmed items (mở, chờ chủ nợ xác nhận — không chặn build):**
  - DEBT-ES-09 (Xu): browser verification (render) của DOC-058 + xác nhận closure DEBT-ES-05 (đăng ký artifact). Schema/projection verification đã PASS (LOG-006); chỉ còn bước browser.
  - DEBT-ES-10 (Xu): closure Batch 1 — inbound-link audit + CI regression disposition (diện fail độc lập 0.300 đã biết cần disposition văn bản, không phải fix gate).
  - Nhắc lại (không đổi): DEBT-ES-01/02/07 (Ka — adjudication độc lập, critical path); DEBT-ES-03/04/08 (Xu); DEBT-ES-06 (Ka/Qw).
- **Actions (Batch 2 prep, REPORT-ONLY, không di chuyển file nào):**
  1. Traced toàn bộ phụ thuộc CI (9 consumer C1..C9) và phụ thuộc nội bộ code (6 file) — xem DOC-059 §1/§2.
  2. Suy ra 6 ràng buộc di chuyển bắt buộc (DOC-059 §3), đáng chú ý: 04_CODE/05_TEST phải giữ quan hệ anh em; 06_EVIDENCE là CI write target (tee grounded_abstention_diagnostic.json); rag_experiment_results.json là write target + artifact upload path; CI trigger glob phải đồng bộ.
  3. Ánh xạ old→new đề xuất theo DOC-001 §3/§4 (DOC-059 §4) với điều kiện an toàn từng dòng; KHÔNG thực hiện di chuyển trong commit này.
  4. Cảnh báo dữ liệu ghi rõ: source_id trong fixtures ("00_CORPUS/*.md", "03_ARCHITECTURE/*.md") là định danh logic của dữ liệu freeze/adjudication-scoped, KHÔNG phải đường dẫn vật lý — việc đổi vị trí thư mục không được đụng vào fixture.
  5. Đăng ký DOC-059 trong DOC-055 (v1.2); DOC-056 Batch 2 NOT_STARTED → IN_PROGRESS; DOC-058 đồng bộ (thêm DEBT-ES-09/10, Batch 2 IN_PROGRESS).
- **Status:** DONE cho Batch 2 prep (mapping + trace). Di chuyển thư mục CHƯA thực hiện — chờ một commit di chuyển đồng bộ CI theo DOC-059 §3. Mọi gate status giữ nguyên (independent gate FAIL 0.300 bảo toàn; Gate A OPEN; Gate C BLOCKED; Release NOT PASS). No release claim.
- **Next:** Vibe tiếp tục các việc không cần xác nhận theo chỉ dẫn thường trực; Xu nhận DEBT-ES-09/10; Ka nhận adjudication. Vibe không tự phê chuẩn.

## LOG-W103-20261109-008 — Batch 2 classification complete (no moves) + Batch 3 WP register DOC-060 (Vibe)
- **Time:** 2026-11-09 (session timestamp, UTC+07)
- **Actor:** Vibe (GLM 5.3 via Vibe Work agent), under Vinh's standing authorization; instruction "xây tiếp, không chờ" applied.
- **Scope:** Governance/structure only. No source, tests, thresholds, fixtures, labels, CI workflow or gates changed. No file moved.
- **Actions:**
  1. Batch 2 classification (per DOC-059 §4): lifecycle skeleton created — 01_DISCOVER, 02_DEFINE, 03_ARCHITECT, 06_VERIFY, 07_ACCEPT, 08_RELEASE, 09_OPERATE — mỗi thư mục có README index ghi phân loại và ánh xạ. Xác minh kỹ thuật: unit tests KHÔNG đọc corpus vật lý (toàn bộ in-memory; fixture nhúng nội dung document), nên giữ 00_CORPUS/03_ARCHITECTURE tại chỗ không ảnh hưởng CI; source_id trong fixture là định danh logic.
  2. Quyết định an toàn: KHÔNG di chuyển vật lý 00_CORPUS (cần phân loại originals vs fixtures trước — điều kiện DOC-056), 03_ARCHITECTURE (source_id logic + audit link), 06_EVIDENCE (CI write target C7 — thuộc Batch 4), 04_CODE/05_TEST (declared legacy source layout theo DOC-001 §4). Mọi di chuyển tương lai = một commit riêng đồng bộ CI theo DOC-059 §3.
  3. Batch 3: tạo 05_BUILD/DOC-060 WP register — 8 WP (01 retrieval core, 02 eval baseline, 03 evidence-support stage, 04 corpus diagnostic, 05 standardization, 06 Gate C design BLOCKED, 07 E2E CLOSED, 08 retrieval remediation OPEN) đầy đủ owner/reviewer/deps/acceptance/status/evidence theo DOC-001 §6. 05_BUILD chỉ chứa mapping/coordination, không phải canonical source (DOC-001 §4).
  4. Đồng bộ: DOC-055 đăng ký DOC-060 + các README lifecycle; DOC-056 Batch 2/3 progress notes; DOC-058 batch table + WP index.
- **Status:** Batch 2 mapping/classification DONE — physical moves DEFERRED with recorded rationale (batch IN_PROGRESS cho tới khi di chuyển hoặc có disposition văn bản); Batch 3 register DONE (build-level, chờ Xu xác nhận). Gate statuses unchanged: independent gate FAIL 0.300 bảo toàn; Gate A OPEN; Gate C BLOCKED; Release NOT PASS. No release claim.
- **Next:** Xu review DOC-060 + xác nhận; Batch 4 (EVIDENCE migration + link audit) và các di chuyển vật lý theo DOC-059 §3; Ka adjudication vẫn là critical path. Vibe không tự phê chuẩn.

## LOG-W103-20261127-001 — Inbound-link audit + CI disposition (Batch 1) + Batch 4 prep audit; phát hiện drift evidence trên main (Vibe)
- **Time:** 2026-11-27 (session timestamp, UTC+07)
- **Actor:** Vibe (GLM 5.3 via Vibe Work agent), under Vinh's standing full-build authorization + "xây tiếp, không chờ" (2026-11-09).
- **Scope:** Audit report-only (DOC-061). No source, tests, thresholds, fixtures, labels, CI workflow or gates changed. No file moved or deleted.
- **Actions:**
  1. Batch 1 inbound-link audit: 4/4 legacy pointer xác thực đúng target (00_ROOT/WORK_MANIFEST.md → DOC-001; BIEN_BAN.md → DOC-034; KE_HOACH_THI_CONG_XU.md → DOC-045; NHAT_KY_HOP_THI_CONG.md → DOC-035). PASS.
  2. CI regression disposition (Batch 1): fail duy nhất là independent gate 0.300 vs 0.8 — đặc tính dữ liệu/gate (EVD-011), không do di chuyển tài liệu. Disposition văn bản trong DOC-061 §4; gate giữ nguyên.
  3. Batch 4 prep: 06_EVIDENCE có đúng 1 write target vật lý (CI tee grounded_abstention_diagnostic.json, C7) + 26 file cần hash/readback khi di chuyển. Chưa di chuyển.
  4. PHÁT HIỆN: nhánh main (head 83f39944) có thư mục lạc work/103/06_EVIDENCE/ với 4 file lịch sử KHÔNG có trên nhánh làm việc — toàn bộ chuỗi blind-labeling gate Ka/Qw V1→V5 (BLIND_LABELING_GATE_STATUS_20261028.md + 3 review record V4), chốt ở "manifest hash/byte-size verification FAIL; freeze BLOCKED". Không copy im lặng (DOC-057 policy); đề xuất Xu/Ka xử lý. Đây là bối cảnh trực tiếp cho DEBT-ES-02/07.
  5. Đăng ký: DOC-061 (DOC-055), EVD-012 (DOC-057), DOC-056 Batch 1 note, DOC-058 sync.
- **Status:** DONE cho audit + disposition (build-level). Batch 1 sẵn sàng closure chờ Xu; Batch 4 prep xong. Gate statuses unchanged: independent gate FAIL 0.300 bảo toàn; Gate A OPEN (DEBT-ES-02/07, bổ sung bối cảnh chuỗi V1–V5); Gate C BLOCKED; Release NOT PASS. No release claim.
- **Next:** Xu xác nhận Batch 1 closure + quyết định xử lý drift trên main; Ka dùng chuỗi V1–V5 (main) làm bối cảnh adjudication; Vibe sẵn sàng thực hiện Batch 4 di chuyển đồng bộ CI khi được duyệt. Vibe không tự phê chuẩn.

## LOG-W103-20261127-002 — Adjudication handover package DOC-062 (Ka) + decision pack (Xu) (Vibe)
- **Time:** 2026-11-27 (session timestamp, UTC+07)
- **Actor:** Vibe (GLM 5.3 via Vibe Work agent), under standing authorization.
- **Scope:** Handover/administration only. No source, tests, thresholds, fixtures, labels, CI workflow or gates changed. No adjudication performed by Vibe.
- **Actions:**
  1. Created DOC-062: gói bàn giao adjudication — 4 artifact với git blob SHA làm neo toàn vẹn tạm (4c19b678 / 4f782f2d / ed26f8f8 / 00bb8f89 tại head a310db46); Ka tính SHA-256 lúc freeze theo B5 (sandbox không có crypto.subtle, ghi rõ trong DOC-062).
  2. DOC-062 §2: 5 nhóm row cần chú ý (Q004/Q008 documented absence + kỷ luật T2; Q044 contract probe; Q037/Q045 duplicate-content citation; Q040 retrieval miss; Q015/Q023/Q050 negative-form) — quan điểm tác giả, quyết định cuối thuộc Ka.
  3. DOC-062 §3: bối cảnh chuỗi blind-labeling V1–V5 trên main (freeze BLOCKED ở manifest hash verification) — Ka cần xác thực lại nguồn file trước khi freeze.
  4. DOC-062 §4: pack 5 quyết định cho Xu (Batch 1 closure, main drift, DEBT-ES-09/05, Gate C inputs, Batch 3 register).
  5. Đăng ký DOC-062 (DOC-055), EVD-013 (DOC-057), DOC-058 sync.
- **Status:** DONE cho handover package. Gate A adjudication vẫn OPEN và là critical path; mọi gate status giữ nguyên (independent gate FAIL 0.300 bảo toàn; Gate C BLOCKED; Release NOT PASS). No release claim.
- **Next:** Ka nhận DOC-062 và adjudicate; Xu xử lý 5 quyết định. Vibe không tự phê chuẩn.


## LOG-W103-20261127-003 — Xu decision pack after DOC-062 handover
- **Time:** 2026-11-27 12:11 UTC+07 (session-local)
- **Actor:** Xu / AI-01, Work 103 coordinator; decisions recorded within delegated coordination scope. Vinh remains final authority.
- **Basis:** DOC-062 at commit ba82151ef6ac563224f4371334029b81461e213a; DOC-061; DOC-056; DOC-059; DOC-060; DOC-055; DOC-057; DOC-058.
- **Integrity check:** Re-fetched the four DOC-062 adjudication artifacts at this exact branch head. Git blob SHAs match all four anchors in DOC-062: contract V3 4c19b678e9ff37062081c0420c9de96f2852adfd; decision set V1 4f782f2d37620937f054de4a9c3a1a476b4ad7d9; fact specs V1 ed26f8f8ced43a4fcd631510f9882d2bd2d93301; fact specs V2 00bb8f89e7fe380ee5c8695a4d81002a62a688cb. These are Git blob anchors, not SHA-256. DOC-062 itself and its registrations were read back at the same head.
- **Decision 1 — Batch 1:** APPROVED CLOSED at governance/build-organization level. Basis: DOC-061 confirms legacy pointer audit 4/4 PASS and written disposition of the known independent-gate CI failure. This closure does not change the independent evaluation gate: FAIL 0.300 vs floor 0.8 remains preserved.
- **Decision 2 — main-branch evidence drift:** KEEP the four main-only historical blind-labeling records in place and preserve their current provenance. Do not copy them to the Work 103 branch, delete them from main, or rewrite history yet. Ka may use them as read-only historical context for V1–V5; any future import requires source/hash verification and an explicit mapping/commit.
- **Decision 3 — DEBT-ES-05 / DEBT-ES-09:** DEBT-ES-05 (document/evidence registration) CLOSED by Xu after exact readback of DOC-055 (DOC-062) and DOC-057 (EVD-013). DEBT-ES-09 remains OPEN: browser verification of DOC-058 has not been performed in this session. DOC-058 remains NOT VERIFIED.
- **Decision 4 — Gate C:** KEEP BLOCKED. No Gate C design approval or implementation until Ka's independent adjudication of DEBT-ES-01/02/07 is completed and citation-source alignment (DEBT-ES-08) is explicitly resolved. EVD-009..013 are inputs, not automatic approval.
- **Decision 5 — Batch 3:** APPROVED CLOSED for WP register and source/CI mapping only. DOC-060 contains WP-103-01..08 and DOC-059 maps CI consumers C1..C9 and code/data dependencies. No physical source/test/evidence migration, code move, or runtime validation is implied.
- **Ka handover:** DOC-062 is READY as a versioned package, but no verified dispatch/recipient ACK is available in the current session. Ka adjudication is NOT STARTED/NOT ACKNOWLEDGED here. Ka must independently inspect the four artifacts, compute SHA-256 at freeze under B5, and record per-row decisions/rationales/resolutions. Xu does not substitute for Ka.
- **Non-changes:** no labels, fixtures, thresholds, source code, rag_retrieval.py, rag_eval.py, tests, CI workflows, independent gate or release status changed. Unit suites previously reported PASS on Python 3.11/3.12 remain build-level evidence only. Release remains NOT PASS.
- **Result:** Xu decisions 1–5 recorded; no technical gate was promoted. Next critical path is Ka's independent adjudication; after that Xu may resume Gate C design and resolve DEBT-ES-08. Batch 4 migration remains PREPARED only and requires a single coordinated commit including CI C7 tee path plus hash/readback/link checks.
## LOG-W103-20261127-003 — Ka independent adjudication DEBT-ES-01/02/07
- **Time:** 2026-11-27 (UTC+07).
- **Actor:** Ka — independent adjudicator.
- **Scope:** Read-only review of DOC-062 handover, Contract V3, Decision Set V1, Fact Specs V1/V2, Qw V5, Manifest V4, corpus fixtures, implementation and Gate B tests. No source/test/label/fixture/threshold/CI/gate changes.
- **Integrity:** Git blob anchors matched DOC-062. SHA-256 computed over exact UTF-8 text returned by GitHub for all four artifacts; values recorded in DOC-063.
- **Findings:** DEBT-ES-01 FAIL (absence source binding and scope-limited flag semantics defects; support-source scope needs explicit rule); DEBT-ES-02 PARTIAL (13 rows = 11 gate-counted + 2 pending; row semantics reviewed, but B5 record/freeze remains blocked); DEBT-ES-07 FAIL (Q009 mismatch with Qw V5; Q015/Q020/Q023 polarity mislabels; Q037 source alignment unresolved).
- **Xu decisions respected:** Batch 1 / DEBT-ES-10 CLOSED; main-only blind-label history kept in place; DEBT-ES-05 CLOSED; DEBT-ES-09 OPEN and DOC-058 NOT VERIFIED; Gate C BLOCKED; Batch 3 register/mapping closure only.
- **Status:** DOC-063 created and registered as EVD-014. Gate A remains OPEN/BLOCKED; Gate C BLOCKED; independent retrieval gate FAIL 0.300 vs 0.800; Release NOT PASS. No PASS or E2E claim.
- **Next:** correct contract and fact specs in new versioned artifacts only after authorized review; obtain Xu freeze/blind-process attestation; resolve DEBT-ES-08 before Gate C.


## LOG-W103-20261127-004 — Journal identifier correction and Git readback
- **Time:** 2026-11-27 (UTC+07).
- **Actor:** Ka — independent adjudicator / journal custodian for this review session.
- **Scope:** Append-only metadata correction; no historical entry content rewritten.
- **Finding:** DOC-035 contains two headings using identifier LOG-W103-20261127-003: the first records Xu's five decisions; the second records Ka's independent adjudication of DEBT-ES-01/02/07.
- **Correction:** Preserve both historical blocks exactly as committed. For unambiguous future references, the second block (Ka independent adjudication) is designated LOG-W103-20261127-004 by this addendum. The first LOG-W103-20261127-003 remains Xu's decision record. DOC-063 remains the canonical adjudication artifact; EVD-014 remains its evidence registration.
- **Git verification:** DOC-063 exists on `work/103-rag-retrieval-capability` with blob SHA `c66bcfb7cee83a7819a9d399c4cb26dd26e847b6`; commit `fce400abd8687bb992638673c264ae65019a9709`. Branch comparison from that commit reports 3 commits ahead, 0 behind.
- **Gate boundary:** DEBT-ES-01 FAIL; DEBT-ES-02 PARTIAL / FREEZE BLOCKED; DEBT-ES-07 FAIL. Independent retrieval gate FAIL 0.300 vs 0.800; Gate C BLOCKED; Release NOT PASS.
- **Next:** Keep DOC-063 as report-only finding. Any contract/spec correction must use versioned artifacts and separate authorization; no gate promotion by this journal correction.


## LOG-W103-20261127-004 — Dashboard synchronization after Ka adjudication
- **Time:** 2026-11-27 12:xx UTC+07 (session-local; exact minute not asserted).
- **Actor:** Ka — documentation synchronization.
- **Scope:** DOC-058 read-only dashboard projection updated to reflect DOC-063/EVD-014 findings and current Gate/debt states. No source, tests, labels, fixtures, thresholds, CI workflows or gate logic changed.
- **Changes:** DOC-058 version 1.1; Gate A remains OPEN/BLOCKED; DEBT-ES-01 FAIL, DEBT-ES-02 PARTIAL / B5 freeze BLOCKED, DEBT-ES-07 FAIL; EVD-014 added to evidence index; Gate C remains BLOCKED pending DEBT-ES-08; DOC-058 browser verification remains NOT VERIFIED.
- **Git:** Dashboard update committed as 707bca66742e27b17ee11c6025f3d2465eaea829. Exact branch readback verified; DOC-058 blob SHA 3f4370b1093b8e425f824075736baf4614a41be3. Branch head at verification: 707bca66742e27b17ee11c6025f3d2465eaea829.
- **CI:** No status checks or workflow runs were returned for this documentation-only commit; this is not a CI PASS.
- **Branch relation:** work/103-rag-retrieval-capability is 128 commits ahead and 1828 behind main at this check. Branches are diverged; no merge, rebase, force-push or main synchronization was attempted.
- **Result:** GitHub branch synchronized for DOC-058 and exact readback PASS. Independent retrieval gate remains FAIL 0.300 vs 0.800; Gate A/C blocked; Release NOT PASS.


## LOG-W103-20261127-005 — Timestamp clarification for LOG-004
- **Time:** 2026-11-27 (UTC+07; minute not captured).
- **Correction:** The `12:xx` text in LOG-W103-20261127-004 is a placeholder, not an asserted clock time. The verified event ordering and Git commit references remain unchanged.
- **Reason:** Preserve the append-only journal while explicitly correcting an imprecise timestamp.

## LOG-W103-20261208-001 — Contract V4 DRAFT (DOC-064) + code/test corrections F01/F02/F03 (Vibe)
- **Time:** 2026-12-08 16:40 (UTC+07; session timestamp).
- **Actor:** Vibe (GLM 5.3 via Vibe Work agent), under Vinh's Git-only authorization; Xu decision "ACCEPT RECEIPT" moved Vibe to Contract V4 → code corrections → tests → SHA-256 → delivery report.
- **Scope:** Contract draft + Gate B stage corrections only. No changes to `rag_retrieval.py`, `rag_eval.py`, thresholds, fixtures, labels V3, Qw V5, CI workflows, decision set V1 or fact specs V2. No gate promoted; no merge.
- **Actions:**
  1. Authored DOC-064 `03_ARCHITECTURE/EVIDENCE_SUPPORT_STAGE_CONTRACT_V4_DRAFT.md` (status DRAFT — PENDING APPROVAL): F01 absence source-binding (mandatory non-empty `source_scope`; candidate `source_id` must be bound or wildcard), F02 flag semantics (only exceeding-scope absences suppressed when scope-limited output disabled; covered source-local absence stays admissible), F03 versioned decision (`query_scope` does NOT filter support candidates; optional declared support `source_scope`; citation alignment stays with Gate C / DEBT-ES-08), T2 disposition for Q004/Q008/Q015/Q023/Q037/Q040/Q044/Q045, and a findings-mapping transparency note (F04–F06 labels not found on Git; candidate referents recorded for Xu/Ka adjudication).
  2. Corrected `04_CODE/rag_evidence_support.py` accordingly (absence binding + flag semantics + optional support `source_scope`; validator requires non-empty absence `source_scope`, validates declared support `source_scope` type).
  3. Extended `05_TEST/test_rag_evidence_support.py` with 12 negative/binding tests (ContractV4CorrectionTests).
  4. Local verification: Gate B suite 46/46 PASS; `test_rag_retrieval` / `test_rag_eval` / `test_rag_evidence_support_corpus_eval` PASS; decision-set runner verdict PASS (11 gate rows); corpus diagnostic exit 0. CI run evidence to be attached by Qw.
  5. Registered DOC-064 (DOC-055) and EVD-015 (DOC-057); SHA-256 of the three changed/added artifacts recorded in EVD-015.
- **Status:** DONE for draft + build-level corrections. DOC-064 is a DRAFT — Vibe does not self-approve, does not open Gate A/C, does not merge. Gate statuses unchanged: Gate A OPEN/BLOCKED; Gate C BLOCKED; independent retrieval gate FAIL preserved (0.300 vs 0.800); Integration BLOCKED; Release NOT PASS. No release claim.
- **Next:** Ka independent review of DOC-064 + the F01/F02/F03 implementation; Qw runs CI/tests independently; Xu adjudicates the findings mapping and approves/amends the contract; Vinh holds final approval.

## LOG-W103-20261208-002 — Vi nhận ủy quyền Build Owner; thiết lập Auto E2E (GitHub Actions)
- **Time:** 2026-12-08 (UTC+07; session timestamp, minute not asserted).
- **Actor:** Vi | CODER / BUILD OWNER; delegated by Vinh in this conversation.
- **Scope:** kế thừa PR #89 và nhánh `work/103-contract-v4-f0106`; thiết lập kiểm thử tự động offline có ranh giới rõ; không tự adjudicate findings F04–F06; không merge/deploy.
- **Actions:**
  1. READ/TRACE PR #89, commit `e52c3642a0fc12bf4ebdec8826d6f2ada2edcc7e` và `ea6dca0c4a70736dedebd4c33ed314711022c79d`; xác nhận PR Draft, chưa có review, workflow runs cho commit `ea6dca0` không có.
  2. Thêm `.github/workflows/work103-auto-e2e.yml` trên nhánh Work 103. Commit: `81ae6c0c9e7f77eb964a537d8e895cb3ee6e7887`; workflow blob: `4bef3a0b5e28ea6b42d0221b8168947d01bc2d21`.
  3. Workflow có compile, unittest discovery, Gate B decision-set replay, corpus fixture diagnostic, retrieval-quality diagnostic và trạng thái live integration. Retrieval FAIL được ghi nhận tường minh; không đổi threshold/label; live integration được đánh dấu NOT RUN/BLOCKED, không gọi production.
  4. GitHub Actions run #2 / ID `48097524489` được GitHub trả về trạng thái queued, sau đó các job được thấy in_progress. Chưa có kết quả hoàn tất tại thời điểm ghi log.
  5. Tạo DOC-065 mô tả pipeline, triggers, evidence retention, stop rules, phân quyền review/QA/adjudication và ranh giới nghiệm thu.
- **Status:** BUILD STEP — AUTOMATION WIRED / FIRST RUN IN PROGRESS. Không phải test PASS, acceptance hay release. PR #89 Draft, unmerged.
- **Next:** đọc kết quả run #48097524489; sửa lỗi workflow/test nếu có; hoàn thiện F04–F06 sau khi có nguồn adjudication đủ thẩm quyền; bàn giao Ka/Qw/Xu độc lập; chỉ thực hiện live integration khi có Core/MCP authority và endpoint được duyệt.
- **Integrity:** chỉ thêm workflow và DOC-065 trên branch; không sửa V3, labels, fixtures, thresholds, retrieval gate hoặc main.
- **Signature:** [KÝ: VI | CODER]

## LOG-W103-20261208-003 — Sửa workflow và xác minh Auto E2E lần đầu
- **Time:** 2026-12-08 (UTC+07; GitHub Actions timestamps 15:47Z; no unsupported local-minute claim).
- **Actor:** Vi | CODER / BUILD OWNER.
- **Scope:** sửa lỗi cấu hình CI phát hiện ở lần chạy đầu; xác minh pipeline trên commit chính xác; không đổi code retrieval, thresholds, fixtures, labels hay gate disposition.
- **Findings / correction:**
  1. Run #2 `48097524489` failed before tests: `actions/setup-python` rejects `cache: false`; offline tests were skipped. Đây là lỗi cấu hình workflow, không phải lỗi test của Work 103.
  2. Removed the unsupported cache setting; fix commit `2e550f0f4179812c54a2d1b5c5fd9adea534c302`.
- **Verification:** GitHub Actions run #9 `48097794416` COMPLETED / SUCCESS on exact commit `2e550f0f4179812c54a2d1b5c5fd9adea534c302`.
  - Compile: 5 Python modules PASS.
  - Unit/regression: 107 tests PASS.
  - Gate B decision set: all 11 gate-counted rows PASS; pending rows remain `Q008-PENDING`, `Q037-PENDING` and are not promoted.
  - Fixture retrieval → evidence-support diagnostic: completed; report artifact uploaded.
  - Retrieval-quality diagnostic: report collected; a green diagnostic job does NOT mean retrieval quality gate PASS.
  - Artifacts: offline evidence ID `16183088696`, digest `5c293b47551044ea9ec9c73c56f081c5f15c7bec9686f5285fd4fd315dad555c`; retrieval report ID `16182549265`, digest `84c8c5f50e0d2a73202817c1dec1cfc63d8cf42a845233d0f38807de02daa171`.
- **Boundary:** live MCP :8020 → Core :8000 remains NOT RUN / BLOCKED. Historical retrieval gate FAIL 0.300 vs floor 0.800 unchanged. Contract V4 remains DRAFT; F04–F06 mapping unresolved; PR #89 remains Draft/unmerged.
- **Next:** continue traceable remediation and contract/test completion; obtain Xu/Ka adjudication for F04–F06; independent QA/review; do not promote Gate A/C or release.
- **Signature:** [KÝ: VI | CODER]

## LOG-W103-20261208-004 — Tạo Fact Specs V3 DRAFT theo adjudication DOC-063
- **Time:** 2026-12-08 (UTC+07; session timestamp).
- **Actor:** Vi | CODER / BUILD OWNER.
- **Source:** Ka's independent adjudication report DOC-063 §4; immutable Fact Specs V2 and frozen fixture.
- **Actions:**
  1. Created `05_TEST/EVIDENCE_SUPPORT_FACT_SPECS_V3_DRAFT.json` (50 rows; V2 untouched).
  2. Transcribed Ka's dispositions: Q009 SUPPORTED; Q015/Q020/Q023 CONTRADICTED with patterns moved from support to negation; Q037 explicitly remains pending source alignment (expected architecture.md vs observed RAG_RETRIEVAL_ARCHITECTURE.md; no alias approved).
  3. Added `05_TEST/test_fact_specs_v3_draft.py` to validate schema and the row-level dispositions without promoting labels.
  4. Added DOC-066 to record rationale, scope boundaries and Xu/Ka follow-up.
- **Authority caveat:** DOC-063 supports the five row findings. The candidate mapping to Xu's separate F04–F06 labels remains UNCONFIRMED; Vi does not claim Xu approval or freeze.
- **Status:** V3 DRAFT only; no fixture/label V5/threshold/retrieval code changed; Gate C remains BLOCKED; no Gate or release promotion.
- **Next:** Auto E2E on the new commit; Ka independent verification; Xu confirm F04–F06 mapping and freeze/attestation; DEBT-ES-08 resolution before Gate C.
- **Signature:** [KÝ: VI | CODER]

## LOG-W103-20261208-005 — Auto E2E xác minh Fact Specs V3 DRAFT
- **Time:** 2026-12-08 (UTC+07; GitHub Actions timestamp 15:51Z).
- **Actor:** Vi | CODER / BUILD OWNER.
- **Exact commit:** `4fc734c592e3cbf1fc8a4ac9f2b4fcebf78bb2f2`.
- **Evidence:** GitHub Actions run #21 / ID `48098586153` COMPLETED / SUCCESS.
  - Compile: 5 Python modules PASS.
  - Unit/regression: 113 tests PASS, including six `test_fact_specs_v3_draft.py` tests.
  - Fact Specs V3 DRAFT validates against frozen fixture; Q009/Q015/Q020/Q023 dispositions and Q037 pending-source-alignment checks pass.
  - Gate B decision-set replay and report-only corpus pipeline completed; offline evidence artifact ID `16183209940`, digest `b9b3f189bb41a2e8ff83552915fac0213ea1fffe07ec78f639b59d14c4b39755`.
  - Retrieval-quality job is diagnostic/report-only; no retrieval gate PASS inferred.
- **Status:** Auto E2E offline pipeline PASS on exact commit. Product acceptance remains BLOCKED: independent retrieval quality gate FAIL 0.300/0.800; Gate A freeze/adjudication pending; Gate C/DEBT-ES-08 pending; live MCP :8020 → Core :8000 NOT RUN; PR #89 Draft/unmerged.
- **Next:** Ka independent review DOC-064 + DOC-066/V3; Xu confirms F04–F06 mapping and corpus freeze; live integration only after approved Core-owned endpoint and authority.
- **Signature:** [KÝ: VI | CODER]

## LOG-W103-20261208-006 — F06 value-pattern repair and Auto E2E run #31
- **Time:** 2026-12-08 (UTC+07; GitHub Actions timestamps 16:17Z).
- **Actor:** Vi | CODER / BUILD OWNER.
- **Repair:** Implemented F06 in `rag_evidence_support.py`: every value pattern now requires capture group 1 and non-empty string `value_scope`; runtime never falls back to `match.group(0)`. If group 1 is absent/blank for a particular match, no value is extracted from that match.
- **Contract:** amended DOC-064 V4 DRAFT §6A; V3 remains immutable; DOC-064 still pending independent review/approval.
- **Tests:** added four F06 tests. Exact commit `ea5f497c59b9d668e85b5aec7b44f2072003ebae`; Auto E2E run #31 / `48104130201` COMPLETED SUCCESS; 5 modules compile; 117 unittest tests PASS; Gate B runner and fixture diagnostic completed.
- **Frozen retrieval benchmark:** `rag_eval.py` verdict PASS at min_score 0.35: hit@5 1.000; precision@5 0.817; recall@5 0.980; MRR 1.000; no-answer accuracy 0.867; answered rate 1.000; latency 0.03 ms. Configured floors: 0.90/0.80/0.90/0.90/0.80/0.90 respectively. Two near-miss leaks remain: ONT optical signal and Hanoi Q4 revenue.
- **Artifacts:** offline evidence `16187124810`, digest `ea7a312d8d8daa37e9f9fcd7c1990ce76560add29ebfa0a4b2f0a4ddec49fbff`; retrieval report `16188025578`, digest `4364d1d783aaaf50a28fa44461d589089b4e7fb98e722495ea103b08feef278b`.
- **Boundary:** this benchmark PASS is not the independent corpus-aligned Gate C result. Historical Gate C remains FAIL 0.300/0.800; DEBT-ES-08, corpus freeze, independent review and live MCP :8020 → Core :8000 remain pending/blocked. PR #89 remains Draft/unmerged; no release promotion.
- **Signature:** [KÝ: VI | CODER]

## LOG-W103-20261208-007 — Hoàn thiện F04/F05, version hóa decision set và xác minh Auto E2E run #88
- **Time:** 2026-12-08 (UTC+07; GitHub Actions timestamp 16:32Z).
- **Actor:** Vi | CODER / BUILD OWNER.
- **Task basis:** W103-WP-V4-01 authoritative repair task pack; Git-only implementation on `work/103-contract-v4-f0106`; Sandbox used as instruction/reference only.
- **Changes:**
  1. F04: added base `query_proposition`, `query_polarity` and base-relative pattern polarity. Matching evidence supports only when its polarity equals the query polarity; mismatch is CONTRADICTED. Q050 is explicitly NEGATED and its negative-source pattern supports it.
  2. F05: strengthened decision-set and Fact Specs validators for top-level/row status, author/reviewer distinction, required initial_label/resolution, and reviewer+resolution on independently dispositioned rows. Pending rows remain pending; no reviewer fabricated.
  3. Created `EVIDENCE_SUPPORT_DECISION_SET_V2_DRAFT.json`; original V1 untouched; default Gate B runner uses V2 DRAFT.
  4. Extended Fact Specs V3 DRAFT with proposition/polarity and row-level adjudication fields; original Fact Specs V2 and frozen corpus fixture unchanged.
  5. Updated corpus-eval default specs to V3 DRAFT and preserved the actual `PARTIALLY_ADJUDICATED_PENDING_FREEZE` status in report output.
  6. Fixed Auto E2E retrieval diagnostic summary heredoc and ensured diagnostics artifact is valid JSON; previous run #76 was cancelled and run #82 failed while wiring new schema; these were not reported as PASS.
- **Verification:** run #88 / `48107282056` COMPLETED / SUCCESS on exact commit `85a67ac184248d7b4e769ff90064e2a478f23684`.
  - 5 modules compiled; 136 tests PASS.
  - Gate B V2 DRAFT: 11 counted rows PASS; Q008/Q037 pending.
  - Corpus pipeline: 49/50 MATCH; 0 no-answer leaks; 0 false abstentions; 1 contradiction missed (Q040); 2 citation misaligned (Q037/Q045); 2 expected-source misses.
  - Retrieval benchmark: PASS at min_score 0.35; hit@5 1.000; precision@5 0.817; recall@5 0.980; MRR 1.000; no-answer accuracy 0.867; answered rate 1.000; avg latency 0.021ms; two near-miss leaks remain.
  - Offline artifact `16189460561`, SHA-256 `fb090aa12a65c00485400f35b5a95cb1b5bf4b8359f7d5a9e2783dffbd7f422b`; retrieval artifact `16189475876`, SHA-256 `9f9540551bc5f41a054ebc560f121768df2be88c7dd1e8a8d7028f80883a5418`.
- **Interpretation:** Q037/Q045 source alignment remains DEBT-ES-08; Q040 remains CONTRADICTION_MISSED / INSUFFICIENT_EVIDENCE at the frozen operating point. No threshold, ideal label, expected source, fixture or blind-label change. Independent corpus-aligned Gate C FAIL 0.300/0.800 remains separate and unchanged.
- **Status:** F01–F06 implementation + offline Auto E2E build checks PASS on exact commit. Contract V4 DRAFT, independent review, corpus freeze, Gate C and live MCP :8020 → Core :8000 remain pending/blocked. PR #89 remains Draft/unmerged.
- **Signature:** [KÝ: VI | CODER]

## LOG-W103-20261208-008 — F05 hardening sau run #88; Auto E2E run #100 đang chờ
- **Time:** 2026-12-08 (UTC+07; current session; minute not asserted).
- **Actor:** Vi | CODER / BUILD OWNER.
- **Change:** Extended `validate_decision_set` so `INDEPENDENTLY_DISPOSITIONED_BY_KA_PENDING_XU_FREEZE` rows also require non-null reviewer distinct from author and a valid resolution, matching the Fact Specs validator.
- **Regression:** Added `test_f05_ka_disposition_status_requires_reviewer_and_resolution`.
- **Latest branch head:** `5af8001079b90a107cc5884ab2442230072d52ba`.
- **Verification status:** Auto E2E run #100 / `48107965757` observed PENDING; not counted as PASS. Run #98 for prior head `07cfbd5` was cancelled by a later branch push. Last complete verified run remains #88 / `48107282056` on `85a67ac184248d7b4e769ff90064e2a478f23684`, 136 tests PASS.
- **Boundary:** no blind labels, fixtures, thresholds, metric floors, live integration or release status changed. PR #89 remains Draft/unmerged.
- **Next:** inspect run #100 final conclusion and logs; if PASS, update DOC-067/EVD-021 to the exact tested head; if FAIL, repair only the failing contract/test and rerun.
- **Signature:** [KÝ: VI | CODER]

## LOG-W103-20261208-009 — Reconcile Work 28 Runtime MCP quarantine; correct accidental default-branch file write
- **Time:** 2026-12-08 (UTC+07; current session).
- **Actor:** Vi | CODER / BUILD OWNER.
- **Authoritative external dependency read:** Work 28 manifest on `work/28-mcp-tooling-platform`, blob `7b7f566c6d678550f17c196ee3b4589c8362a67f`; Architecture Decision V2 (AD-W28-20261103-001), blob `3720ee455e5bb8e07de1bc4b4756615506ed5799`.
- **Finding:** Work 28 explicitly marks the historical MCP :8020 listener QUARANTINED / DO NOT USE and prohibits all requests, tests, probes, restarts, activation, mutation or traffic. Runtime MCP must be a clean separate deployment with new service/process identity and explicit migration evidence. MCP :8030 is Build/Verification only; Core :8000 remains sole authority.
- **W103 response:** updated RAG architecture, acceptance plan, DOC-065, DOC-067 and Auto E2E workflow to target a newly deployed identity-verified Runtime MCP (endpoint TBD) behind Core authorization. No historical :8020 listener was contacted. Live integration remains NOT RUN / BLOCKED.
- **Integrity correction:** while creating DOC-067, Vi omitted the optional `branch` argument once, so the GitHub Contents API created the file on default `main` (commit `158afca3419131203167ba25dfbc71529a4a5f08`). Vi immediately copied the exact content to the dedicated Work 103 branch (commit `900947431fe6186533e34fffb200b9857caffa07`) and deleted the accidental main-branch file (cleanup commit `1c4ad62ffaeb9dd7b09da8fc160ea7f2534c39c4`). Readback verified the file is present on `work/103-contract-v4-f0106` and returns NOT_FOUND on `main`; the main tree is restored, though the add/delete commits remain in history. No other main-branch file was changed.
- **Status:** W103 source-of-truth remains the dedicated branch/PR #89. Historical :8020 is not a permitted integration target. PR remains Draft/unmerged.
- **Signature:** [KÝ: VI | CODER]

## LOG-W103-20261208-010 — Auto E2E run #119 xác minh F05 hardening và Runtime MCP boundary
- **Time:** 2026-12-08 (UTC+07; GitHub Actions timestamps 16:41Z).
- **Actor:** Vi | CODER / BUILD OWNER.
- **Exact tested commit:** `4c28dd3397520f565b8d10553484a7d7f23a9452`.
- **Run:** GitHub Actions #119 / `48109107460` COMPLETED / SUCCESS.
  - 5 Python modules compiled.
  - 137 unit/regression tests PASS, including F04 polarity, F05 adjudication and F06 value-pattern tests.
  - Gate B V2 DRAFT runner and Fact Specs V3 report-only corpus pipeline completed.
  - Runtime integration status job explicitly records NOT RUN / BLOCKED, new Runtime MCP identity/endpoint missing, historical :8020 quarantined/DO NOT USE, :8030 Build/Verification only. No live endpoint was contacted.
  - Corpus summary: 49/50 MATCH; no-answer leaks 0; false abstentions 0; Q040 contradiction missed; Q037/Q045 citation misaligned; expected source misses 2.
  - Retrieval benchmark PASS at min_score 0.35: hit@5 1.000; precision@5 0.817; recall@5 0.980; MRR 1.000; no-answer accuracy 0.867; answered rate 1.000; latency 0.022ms; two near-miss leaks remain.
- **Artifacts:** offline `16190370926`, SHA-256 `7ee707d118c89e7d6a7a0a26f32203a9310588420710f764baa6920f00567da5`; retrieval `16190825592`, SHA-256 `86022aa9badc882a7228a5b25b92e94a9b20cb5b7ae26f3a71e9b67f66b9f7fe`.
- **Non-blocking warning:** post-job checkout cleanup still reports missing .gitmodules URL for submodule path `room-meeting-ai`; overall workflow success is verified. Vi did not modify unrelated submodule configuration.
- **Boundary:** historical MCP :8020 is not used; no live Runtime MCP/Core integration, Gate A/C promotion, deployment, merge or release.
- **Signature:** [KÝ: VI | CODER]

## LOG-W103-20261208-011 — Auto E2E run #126 trên PR head
- **Time:** 2026-12-08 (UTC+07; GitHub Actions timestamp 16:43Z).
- **Actor:** Vi | CODER / BUILD OWNER.
- **Exact tested head:** `f9f47b4fedb45a04d3989441579163d3b58b0456`.
- **Run:** #126 / `48109466289` COMPLETED / SUCCESS.
  - 5 modules compiled; 137 unit/regression tests PASS.
  - Gate B V2 DRAFT replay and Fact Specs V3 corpus report-only pipeline completed.
  - Runtime boundary job explicitly states NOT RUN/BLOCKED; historical MCP :8020 quarantined/DO NOT USE; MCP :8030 Build/Verification only; no live endpoint contacted.
  - Corpus report: 49/50 MATCH; no-answer leaks 0; false abstentions 0; Q040 contradiction missed; Q037/Q045 citation misaligned; expected-source misses 2.
  - Frozen retrieval benchmark PASS at min_score 0.35; hit@5 1.000; precision@5 0.817; recall@5 0.980; MRR 1.000; no-answer accuracy 0.867; answered rate 1.000; latency 0.022ms; two near-miss leaks remain.
- **Artifacts:** offline `16188758426`, SHA-256 `ece9e14919f04c583ae67c39a5d15056af02c773aa4301f8bcded3ceeeba7951`; retrieval `16191035394`, SHA-256 `86e4411c87dd38b4c6d3c291484b86bac7227e30c5e9f7bf3bc5045f737e1648`.
- **Boundary:** no merge/deploy/gate promotion/release. Gate A/C and live Runtime MCP integration remain blocked.
- **Signature:** [KÝ: VI | CODER]

## LOG-W103-20261208-012 — Auto E2E run #134 xác minh workflow trigger scope
- **Time:** 2026-12-08 (UTC+07; GitHub Actions timestamp 16:45Z).
- **Actor:** Vi | CODER / BUILD OWNER.
- **Exact tested commit:** `032c9217619ceb6784e3177dc5ce9c3076907a55`.
- **Run:** #134 / `48109940930` COMPLETED / SUCCESS.
  - 5 Python modules compiled; 137 tests PASS.
  - Gate B V2 DRAFT replay and Fact Specs V3 report-only pipeline completed.
  - Retrieval benchmark diagnostic PASS; two near-miss leaks remain.
  - Runtime integration job confirms NOT RUN / BLOCKED; new Runtime MCP identity/endpoint not approved; historical :8020 quarantined/DO NOT USE; :8030 Build/Verification only.
- **CI improvement:** trigger paths narrowed to source/contract/test/workflow files. Journal, register, evidence and handoff-report-only updates no longer cause redundant CI executions. This does not reduce code/test/contract coverage.
- **Artifacts:** offline `16188533450`, SHA-256 `1825adce2592aa54bfdab350f807abc4d1b32daff9f84fa913e52bf744ca3ccc`; retrieval `16190726756`, SHA-256 `868eb317e34efd8b3e5bfc6a781ab61df296d300ea84f6fd9ee14d5440f37063`.
- **Boundary:** no live Runtime MCP/Core call, no historical :8020 contact, no merge/deploy/gate promotion/release.
- **Signature:** [KÝ: VI | CODER]

## LOG-W103-20261208-013 — Cập nhật Manifest canonical theo trạng thái Auto E2E và Runtime MCP boundary
- **Time:** 2026-12-08 (UTC+07).
- **Actor:** Vi | CODER / BUILD OWNER.
- **Action:** Updated DOC-001 to v1.1 on the dedicated Work 103 branch: recorded Vinh's build delegation, active feature branch/PR #89, F01–F06 implementation, versioned datasets, Auto E2E run #134 (137 tests), separate retrieval benchmark PASS vs corpus-aligned Gate C FAIL, and Work 28's historical :8020 quarantine / clean Runtime MCP requirement.
- **Status:** Manifest now explicitly says Work 103 remains ACTIVE / IN DEVELOPMENT / NOT RELEASE READY; live integration BLOCKED; no merge/deploy/gate promotion/release.
- **Signature:** [KÝ: VI | CODER]

## LOG-W103-20261208-014 — Thử nghiệm query-constraint guard để xử lý near-miss leaks
- **Time:** 2026-12-08 (UTC+07; GitHub Actions timestamp 16:51Z).
- **Actor:** Vi | CODER / BUILD OWNER.
- **Changes:** Added `rag_query_constraints.py` and opt-in `--constraint-guard` mode in `rag_eval.py`; added unit/integration regression tests; workflow now collects a separate report-only experiment artifact. Baseline retrieval behavior and threshold remain unchanged unless the opt-in flag is used.
- **Exact commit:** `750cfd0de441e773a7055e582e1d707a943b5eaf`; run #146 / `48111081917` COMPLETED / SUCCESS.
  - 6 Python modules compiled; 147 tests PASS.
  - Baseline: hit@5 1.000; precision@5 0.8167; recall@5 0.980; MRR 1.000; no-answer accuracy 0.8667; answered rate 1.000; latency 0.030ms; 2 near-miss leaks.
  - Guarded: hit@5 1.000; precision@5 0.8267; recall@5 0.980; MRR 1.000; no-answer accuracy 1.000; answered rate 1.000; latency 0.034ms; 0 near-miss leaks; 3 constraint rejections.
  - Explicit region/location/measure-period checks filtered the khu B candidate for a khu C query and the Q3/forecast-Q4 report for the Hà Nội Q4 revenue query. A mismatched-region candidate on one answerable query was rejected, but expected-source hit/recall remained unchanged.
- **Decision boundary:** guard remains opt-in/report-only, not enabled by default; Ka independent review, Qw reproduction and Xu approval required.
- **Separate unresolved findings:** Q040 still lacks an explicit supporting source span; Q037/Q045 source alignment DEBT-ES-08 open. DOC-068 is the adjudication request.
- **Artifacts:** offline `16188569829`, SHA-256 `a19bb6b21c3b2005cc3e08a28c0e3314750e49766d040a674a871584e894d91f`; retrieval `16190902551`, SHA-256 `d4d479ef061fd1d4087bfedecbbab68e98d5523e83a92de3c8347a19bc901117`.
- **Signature:** [KÝ: VI | CODER]

## LOG-W103-20261208-015 — Auto E2E run #150 xác minh Contract V4 và guard experiment
- **Time:** 2026-12-08 (UTC+07; GitHub Actions timestamp 16:53Z).
- **Actor:** Vi | CODER / BUILD OWNER.
- **Exact tested commit:** `4729667e481d89e200863c2d8b21efbcc4d705ff`.
- **Run:** #150 / `48111572574` COMPLETED / SUCCESS.
  - 6 Python modules compiled; 147 tests PASS.
  - Baseline benchmark: hit@5 1.000; precision@5 0.8167; recall@5 0.980; MRR 1.000; no-answer 0.8667; answered rate 1.000; latency 0.031ms; two near-miss leaks.
  - Opt-in guard: hit@5 1.000; precision@5 0.8267; recall@5 0.980; MRR 1.000; no-answer 1.000; answered rate 1.000; latency 0.037ms; zero near-miss leaks; three constraints rejected.
  - Guard remains opt-in/report-only; no threshold/label/fixture change.
  - Runtime boundary job confirms NOT RUN/BLOCKED; historical :8020 quarantined/DO NOT USE.
- **Artifacts:** offline `16192010111`, SHA-256 `0a4a3571bbfb68dde3839531ca2f7a7251c14c16424f86ab4c8b4f6e3954683f`; retrieval `16190407126`, SHA-256 `fcf95d82c57823b0b9a008f61d145c1787e91b750b2e710901ced60ab59365ce`.
- **Signature:** [KÝ: VI | CODER]
