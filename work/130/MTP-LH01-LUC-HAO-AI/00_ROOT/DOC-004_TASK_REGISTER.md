# DOC-004 — TASK REGISTER
Work: 130 — MTP-LH01
Updated: 2026-12-03

| Task ID | Task | Owner | Deliverable / evidence | Status |
|---|---|---|---|---|
| T130-001 | Initialize Work 130 and canonical structure. | Xu | Work 130, manifest, DOC-001..004 in Sandbox. | DONE |
| T130-002 | Reconcile W124 discrepancy between Owner statement and runtime listing. | Xu / ROOM-HOP governance | Runtime and registry evidence; no unsupported conclusion. | BLOCKED — runtime view omits W124; registry reconciliation required |
| T130-003 | Obtain full source list and exact editions behind DeepSeek's proposed rules. | DeepSeek / De, coordinated by Xu | Bibliography with page/section references and rule mapping. | PENDING |
| T130-004 | Verify 64-hexagram palace, palace sequence and 世/應 table. | Xu + Claude + independent reviewer | Source-backed table and known-answer tests. | PENDING |
| T130-005 | Verify Nạp Giáp and Lục Thân tables. | Xu + Gemini | Versioned table, source references, test vectors. | PENDING |
| T130-006 | Verify Tuần Không, Lục Thú, Nguyệt Kiến, Nhật Thần and Dịch Mã. | Xu + DeepSeek + Claude | Formal algorithms and boundary tests. | PENDING |
| T130-007 | Define school-dependent rules: Phi/Phục, Hóa Không, Hóa Tiến/Thoái, Hồi Đầu Sinh/Khắc and Dụng Thần. | Xu + reviewers | Policy matrix with unresolved variants. | PENDING |
| T130-008 | Build golden test vector set and adjudicate disagreements. | Xu / QA reviewers | Machine-readable cases plus independent calculation evidence. | BLOCKED — rules not yet frozen |
| T130-009 | Design normalized data model and deterministic engine interfaces. | Xu + Claude | Architecture spec and interface contract. | BLOCKED — P1/P2 prerequisite |
| T130-010 | Implement Core Engine. | To be assigned after design approval | Source, unit tests and regression evidence. | NOT STARTED |
| T130-011 | Implement Expert Rules Engine. | To be assigned after design approval | Rule profiles and traceable outputs. | NOT STARTED |
| T130-012 | Implement LLM explanation layer and safety/uncertainty controls. | To be assigned after engine validation | Evaluation report and examples. | NOT STARTED |
| T130-013 | Independent review and release acceptance. | Vinh + reviewers | Signed review/acceptance evidence. | NOT STARTED |

## Status rules
DONE requires artifact evidence. PASS requires test output. BLOCKED must name the missing prerequisite. A reviewer assignment does not prove receipt or participation.


## Review update — 2026-12-03
| Task ID | Updated disposition | Evidence / note |
|---|---|---|
| T130-004 | IN REVIEW | Main Tụng attribution still requires canonical source; changed Lý verified as Cấn palace, 五世, 世5/应2. 【turn421850search0】【turn421850search1】 |
| T130-006 | IN REVIEW — partial correction | 旬空 corrected: 辛亥→甲辰→寅卯; 庚申→甲寅→子丑. Dịch Mã test mapping broadly consistent. 【turn421850search7】【turn421850search11】 |
| T130-007 | BLOCKED — terminology/source review | Dần Wood generates Tỵ Fire, not Hồi đầu sinh; 寅巳刑 and exact transformed-line labels require school-specific source. |
| T130-008 | BLOCKED | Test Case 1 fails due to incorrect void branch and changed-hexagram 六亲; golden vectors cannot be frozen. |


## Entry 005 — V1.2 review / DOC-005 authorization

- T130-004 (Test Case 1): **PROVISIONAL PASS — CALCULATION SUBSET ONLY**. Full interpretation remains NOT PASS / NOT REVIEWED.
- T130-006 (source-school comparison): **IN PROGRESS** — DOC-005 research draft authorized.
- T130-007 (terminology and transformation relations): **IN REVIEW** — correct Dần–Tỵ classification to Tam Hình, not Tứ Hành Xung; source the label Hóa Tiết / Hóa Sinh Xuất before standardizing.
- T130-008 (ruleset freeze and Core Engine pseudocode): **BLOCKED** pending primary-source comparison and owner decision.


## Review update — 2026-12-03 — DOC-005 V0.1
- T130-006: IN REVIEW — DOC-005 chưa có trích dẫn nguyên văn và định danh bản sách đủ để xác nhận VERIFIED.
- T130-007: IN REVIEW — cần chuẩn hóa thuật ngữ Ám Động, Nhật Phá, Nguyệt Phá, Tam Hình, Hóa Tiết và Hồi đầu sinh/khắc.
- T130-008: BLOCKED — chưa được đóng băng ruleset hoặc viết pseudo-code/Core Engine.
- Gate: DeepSeek phải nộp DOC-005 V0.2; mọi quy tắc thiếu quyển/chương/trang/tờ/cột và nguyên văn phải hạ xuống PARTIAL hoặc UNVERIFIED.

## Review update — 2026-12-03 — DOC-005 V0.2
- T130-006: IN REVIEW — matrix structure accepted; primary-source evidence and exact edition/page references still missing.
- T130-007: IN REVIEW — neutral transformation direction accepted; school-specific terminology and judgement remain unverified.
- T130-008: BLOCKED — no ruleset freeze; no Core Engine pseudo-code or implementation authorization.
- Additional provisional data contract decisions:
  - Preserve is_month_broken as the observed fact; rescue conditions are separate tri-state fields (true/false/unknown).
  - Record Tam Hinh as a neutral branch relation; Five-Element relation is a separate neutral field. No combined severity score.
  - Record day clash neutrally; do not classify Ám Động / Nhật Phá until source profile is approved.
  - Keep strength_adjustment = null and judgement = not_assigned.


## Review update — 2026-12-03 — DeepSeek Evidence Portfolio / Xu audit
- T130-003: IN REVIEW — DeepSeek supplied repository names and quotations, but exact edition/item URLs and page/leaf/column locators are incomplete. Xu created DOC-005 independent audit.
- T130-006: PARTIAL — six 旬空 pairs TEXT VERIFIED in inspected digital transcriptions; claimed 卜筮全書 volume locator needs correction. Full school/edition profile remains open.
- T130-007: PARTIAL / UNVERIFIED — Tam Hình and Ám Động source text found but DeepSeek's source/volume/wording attribution has errors; Hóa Tiết quotation remains UNVERIFIED.
- T130-008: BLOCKED — evidence package is not sufficient to freeze the ruleset or authorize pseudocode/Core Engine.


## Review update — 2026-12-03 — DOC-005 V0.3 Xu independent review
- T130-003: IN REVIEW — three direct digital-text pages now supplied and inspected; exact physical edition/leaf metadata remains incomplete.
- T130-006: PARTIAL / TEXT VERIFIED — six 旬空 pairs verified in digital transcription; complete day-pillar routine and test vectors still pending.
- T130-007: PARTIAL / TEXT VERIFIED — 三刑 and 暗動/破 excerpts verified in digital transcription; neutral facts only, no judgement or strength weighting. 化洩 remains UNVERIFIED.
- T130-008: BLOCKED — source excerpts do not yet constitute an approved ruleset or golden test suite; no Core Engine pseudocode/implementation authorization.


## Review update — 2026-12-03 — DOC-006 v0.1
- T130-006: IN REVIEW — six-pair table remains TEXT VERIFIED — DIGITAL TRANSCRIPTION; full timestamp-to-day-pillar derivation and Zi-hour/day-boundary conventions are not yet approved.
- T130-003: IN REVIEW — edition verification remains open; require item-level catalogue metadata and scan/leaf comparison, not repository name alone.
- T130-008: BLOCKED — prepare direct lookup vectors as candidate tests only; timestamp-boundary vectors cannot be frozen until DOC-006 conventions and independent expected values are approved.
- New artifact: DOC-006_DAY_PILLAR_AND_XUN_KONG_INPUT_SPEC.md v0.1 (DRAFT / RESEARCH ONLY).
- Explicit exclusions: no inferred rule for moving/hidden lines in Tuần Không; no Hóa Tiết judgement; no production pseudocode or implementation.


## Review update — 2026-12-03 — DeepSeek DOC-006 comments / DOC-007
- T130-006: DOC-006 expanded with Xu's review of timezone, solar-time, Zi-hour and solar-term claims. No default UTC+7, EARLY/LATE, or True Solar Time convention approved.
- T130-008: DOC-007 created with 60 valid direct-lookup candidate vectors, 5 invalid/incomplete candidates and 3 out-of-scope cases. Status CANDIDATE ONLY / NOT GOLDEN / NOT EXECUTED; independent reviewer confirmation and Owner approval pending.
- DeepSeek's sample cases are directionally useful, but PASS labels rejected as premature.
- Month branch / solar-term logic is separated from day-pillar / Tuần Không lookup and remains its own P2 source-verification task.
- No timestamp conversion algorithm, ruleset freeze, Core Engine pseudocode or implementation authorization.

- DOC-007 integrity check completed: Sandbox readback and JSON parse succeeded; 60 valid candidates + 5 invalid/incomplete + 3 out-of-scope = 68 unique IDs. Artifact structure verified only; test execution and expected-value independent review remain NOT DONE.

 
## Review update — 2026-12-03 — DOC-007 direct structural audit
- T130-008: INTERNAL STRUCTURAL REVIEW COMPLETE / EXTERNAL REVIEW PENDING — Xu read back DOC-007 and checked all 60 cycle positions, 60 xun mappings and six xun boundaries; no structural mismatch found. This is not test execution, not independent reviewer sign-off and not Golden Test approval.
- DOC-007 V0.1 remains CANDIDATE ONLY / NOT GOLDEN / NOT EXECUTED.
- Five invalid/incomplete cases have sensible distinct expected error labels; runtime layer-by-layer validation remains untested.
- Three out-of-scope cases avoid speculative outputs but need a uniform structured rejection contract in a future revision.
- DeepSeek did not receive the actual JSON and did not perform line-by-line review; Kha supplied checklist-level feedback. Independent reviewer sign-off remains pending.
- New evidence artifact: DOC-008_DOC007_STRUCTURAL_REVIEW_AND_RECONCILIATION.md.
- No ruleset freeze, no Golden Test approval, no Core Engine pseudocode or implementation authorization.

 
## Review update — 2026-12-03 — DeepSeek reviewer handoff preparation
- DeepSeek explicitly requested the actual DOC-007 JSON; it has not yet reviewed individual case_ids. Its response is a review plan and proposed error taxonomy, not a line-by-line review.
- Xu added an error taxonomy recommendation and identical-input/blind-review protocol to DOC-008. No DOC-007 V0.1 content changed.
- Candidate distinction: INVALID_SEXAGENARY_PAIR / INSUFFICIENT_FULL_DAY_PILLAR / MALFORMED_DAY_PILLAR / MISSING_DAY_PILLAR; OUT_OF_SCOPE for unsupported operations; UNVERIFIED_RULE for unapproved rule logic.
- TK_OOS_001..003 remain rejected pending rule/source/profile approval; exact structured error schema awaits Owner decision.
- Historical-source suggestions from DeepSeek for the 60-cycle convention remain leads only; no quotation accepted without exact primary-source locator and transcription check.
- First Golden Test approval, if later granted, must be narrowly scoped to supplied full day-pillar validation + direct Xun Kong lookup, excluding timestamp conversion and all school-dependent interpretation.
- External delivery, independent reviewer response and line-by-line review: NOT DONE. DOC-007 remains V0.1 / CANDIDATE ONLY / NOT GOLDEN / NOT EXECUTED.


## Review packet update — 2026-12-03
- DOC-009_DOC007_V0_1_BLIND_REVIEW_PACKET.md created and read back. It contains the reviewer rubric and verbatim DOC-007 V0.1 JSON (68 unique case IDs: 60 valid, 5 invalid/incomplete, 3 out-of-scope); embedded JSON parsed successfully.
- Status: PREPARED / NOT SENT. No external reviewer delivery or review response is claimed.
- Both reviewers must receive the identical packet; Reviewer B must not see Reviewer A's report before submitting.
- DOC-007 unchanged; CANDIDATE ONLY / NOT GOLDEN / NOT EXECUTED.


## 2026-12-03 — Kha Source & Acceptance Audit received
- Recorded Kha's report in DOC-008 as checklist-level input, ACCEPTED WITH CORRECTIONS.
- Corrected two technical errors before reuse: 丙辰 and 戊午 are valid yang-yang pairs; Xun Kong branches are absent from the ten-day xun, not the 9th–10th days.
- Kha did not directly inspect the primary Chinese source text or demonstrate line-by-line inspection of DOC-007 JSON; no independent TEXT VERIFIED or case-by-case review credit.
- No runtime execution or Golden Test approval.
- DOC-007 V0.1 unchanged; remains CANDIDATE ONLY / NOT GOLDEN / NOT EXECUTED.


## 2026-12-03 — DeepSeek handoff clarification
- De correctly reported that the exact JSON had not reached its separate chat context; Sandbox files are not automatically delivered to external AI sessions.
- De supplied an audit framework/mock only, not a case-by-case review.
- Mock mismatch recorded: De labels Tân Hợi as TK_004, but DOC-007 maps TK_004 to Đinh Mão and Tân Hợi to TK_048. Placeholder ERR_05 / INVALID_INPUT_FORMAT is not an actual DOC-007 case.
- Action: hand off exact byte-identical DOC-007 V0.1 JSON (or DOC-009 embedded JSON) into De's session, then require all 68 actual IDs.
- De status: WAITING_FOR_EXACT_JSON / NOT_REVIEWED. DOC-007 unchanged and not Golden.


## DOC-007 V0.1 — DeepSeek independent review received

- DeepSeek report: 68/68 cases reported PASS at logic/specification review level; 0 FAIL; 0 REVIEW REQUIRED.
- DeepSeek explicitly: TEXT VERIFIED = NONE; RUNTIME EXECUTED = NONE.
- Xu independently inspected attached JSON: 60/60 cycle inputs, 60/60 xun mappings, 60/60 empty-branch pairs, 6/6 boundary transitions, 68 unique IDs.
- Disposition: ACCEPTED AS INDEPENDENT LOGIC REVIEW — WITH SCOPE LIMITS.
- Invalid/incomplete and OOS cases are review of input/error contract and fail-closed specification, not runtime tests.
- DOC-007 V0.1 remains CANDIDATE_ONLY_NOT_GOLDEN_NOT_EXECUTED.
- No ruleset freeze, implementation authorization, or DOC-007 V0.2 authorization follows from this review.


### Record correction / superseding status
- This section supersedes the earlier DOC-004 entry stating De was WAITING_FOR_EXACT_JSON / NOT_REVIEWED. De subsequently confirmed receipt of the actual DOC-007 V0.1 JSON and submitted a 68-case report.
- Correct status: DE_REVIEW_RECEIVED; ACCEPTED AS INDEPENDENT LOGIC REVIEW — WITH SCOPE LIMITS.
- Typographical correction in the prior disposition: read "EDITION VERIFIED" (not "EDlTION VERIFIED"). No edition verification is claimed.


## Next gate — Kha (Gemini) blind independent review

**Status:** PENDING OWNER HANDOFF / NOT REVIEWED.

Purpose:
- Obtain a second independent, blind review of the exact DOC-007 V0.1 JSON.
- Kha must receive the original JSON and the review instructions, but must not receive DeepSeek's 68-case report, Xu's detailed reconciliation, or prior reviewer conclusions before submitting its own report.
- Require Kha to enumerate all 68 actual case IDs, report any missing/duplicate/unrecognized IDs, and separate:
  1. valid direct lookup logic (60 cases),
  2. invalid/incomplete input and expected error contract (5 cases),
  3. out-of-scope fail-closed specification (3 cases).
- Require explicit limits: LOGIC REVIEWED vs TEXT VERIFIED vs RUNTIME EXECUTED. No claim of runtime execution unless code was actually run; no claim of primary-source verification unless exact source text was independently inspected and cited.
- Kha must not silently modify DOC-007 or create Golden status.

Acceptance:
- Exact source JSON supplied to Kha.
- Reviewer report maps every actual case ID to its own conclusion.
- Any mismatch is reproduced with case ID, actual JSON value, expected value, reasoning, and proposed disposition.
- Xu reconciles Kha's report against the original JSON only after Kha submits it.

Until the handoff and report are received, Kha remains PENDING; no review participation or PASS is inferred.


## W130-GIT-001 — GitHub synchronization and DOC-007 integrity test scaffold
- **Status:** SYNCED TO DRAFT PR / CI PENDING.
- **Branch:** `work/130-luc-hao-ai`.
- **PR:** https://github.com/hqtt2026-thevinhvtqni/room-meeting-ai/pull/87 (Draft, open, not merged).
- **Delivered:** WORK_MANIFEST + DOC-001..DOC-009; pytest integrity suite; test README; GitHub Actions workflow.
- **Evidence:** DOC-007 Sandbox/GitHub exact content match (25,959 characters); GitHub blob SHA `1e761928047f3301d4936b8925dd64140eb07f44`.
- **Not verified:** pytest execution / CI result. Initial workflow-run lookup returned no run records.
- **Scope guard:** No Core Engine runtime test; no timestamp-to-day-pillar conversion; no Golden promotion; DOC-007 status unchanged.
- **Next:** Inspect workflow run for PR #87; do not merge until CI and review gates are satisfied.


### W130-GIT-001 execution update — 2026-12-03
- **CI:** PASS — GitHub Actions run `47119395027`, job `144299029874`, `65 passed in 0.08s`.
- **Meaning:** dataset-integrity / expected-vector consistency checks only.
- **Not covered:** production Core Engine, timestamp/calendar conversion, physical source edition verification, Golden Test approval.
- **PR #87:** remains Draft / open / unmerged.


### W130-GIT-001 / KHA-BLIND-REVIEW — current disposition (2026-12-04)
- DOC-009 was fetched from GitHub and inspected. It contains the full immutable DOC-007 V0.1 JSON and blind-review instructions.
- GitHub PR #87 currently has no submitted review records. This is consistent with Kha still being **PENDING / NOT REVIEWED**; no participation is inferred.
- CI is no longer pending: run `47119586439` completed successfully; job `144299707881` concluded `success`. Earlier run `47119395027` also succeeded with explicit pytest output `65 passed in 0.08s`.
- The earlier W130-GIT-001 line saying “Not verified: pytest execution / CI result” is superseded by the CI evidence above.
- Next external dependency: provide DOC-009 (or the exact DOC-007 JSON plus its instructions) to Kha/Gemini in a separate session, without DeepSeek's report or Xu's reconciliation. Await Kha's attributable report before reconciliation.
- PR #87 remains Draft / open / unmerged. No Golden promotion or merge approval.
