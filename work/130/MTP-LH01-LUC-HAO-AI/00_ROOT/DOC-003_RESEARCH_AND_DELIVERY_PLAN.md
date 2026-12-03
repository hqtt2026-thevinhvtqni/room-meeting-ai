# DOC-003 — RESEARCH & DELIVERY PLAN
Work: 130 — MTP-LH01
Owner: Vinh
Coordinator: Xu
Version: 1.0
Date: 2026-12-03

## Objective
Produce a reproducible, source-traceable Lục Hào knowledge and calculation system whose deterministic outputs can be tested independently of any language model.

## Phases and gates
| Phase | Work | Exit criteria | Status |
|---|---|---|---|
| P0 — Initialize | Create Work, manifest, canonical documents, roles and scope. | Work and four documents verified in Sandbox. | DONE |
| P1 — Source & school definition | Identify primary tradition, source hierarchy, exact editions and differences between schools. | Owner-approved convention profile with citations. | IN PROGRESS |
| P2 — Rule specification | Formalize hexagram palace, 世/應, 納甲, 六親, 六神, 旬空, 月建, 日辰, 驛馬, moving-line transformations, 用神 selection. | Every rule has input, output, source, exception and confidence status. | NOT STARTED |
| P3 — Golden test vectors | Build known-answer cases including edge cases and independent calculations. | Two independent reviewers agree or discrepancies are explicitly adjudicated; no unexplained mismatch. | NOT STARTED |
| P4 — Architecture & data model | Specify normalized data tables, deterministic engine interfaces, rule profiles and audit trail. | Architecture review approved by Owner. | NOT STARTED |
| P5 — Core implementation | Implement deterministic calculation and rule evaluation. | Unit tests and regression tests pass against approved vectors. | NOT STARTED |
| P6 — Interpretation layer | Add LLM explanation constrained by verified engine outputs and cited rule profile. | Hallucination checks, traceability and safe uncertainty language pass. | NOT STARTED |
| P7 — Validation & release | Independent review, user acceptance, documentation and release decision. | Owner acceptance and reproducible evidence package. | NOT STARTED |

## Technical architecture
1. Input / Casting adapter: records casting method, timestamp, location/timezone if relevant, and raw outcomes.
2. Deterministic Core Engine: maps raw line values and computes hexagram structures from immutable tables.
3. Expert Rules Engine: applies selected school profile to interpret structural relations and rule interactions.
4. Evidence layer: retains rule IDs, source references, intermediate values and explanation trace.
5. LLM layer: explains only from supplied structured results; must not invent or silently recalculate canonical tables.
6. Human review: unresolved or school-dependent cases are surfaced for explicit decision.

## Quality principles
- Determinism: identical inputs and profile produce identical outputs.
- Provenance: every rule/table has source and version.
- Separation: calculation, expert rules and natural-language explanation are separate.
- Reproducibility: test vectors can be rerun without LLM.
- Uncertainty: school differences and insufficient evidence remain visible.
- No predictive guarantees or fabricated certainty.

## Initial reviewer roles
- Xu: coordinator, architecture synthesis, test orchestration.
- DeepSeek / De: independent academic challenge and source comparison.
- Claude / Cla: algorithm and logic review.
- Gemini / Kha: reference comparison.
- Grok / Go: adversarial challenge.
Assignments are proposed roles only; actual participation requires attributable responses/artifacts.

## Immediate next actions
1. Collect and normalize the DeepSeek report and its cited sources.
2. Request exact references and corrected derivations for the flagged test cases.
3. Build a source comparison matrix for palace attribution, 世/應, Nạp Giáp, Lục Thân, Tuần Không, Dịch Mã and moving-line transformations.
4. Freeze no rule until source and convention are explicit.


## Addendum — 2026-12-03 — Day-pillar / Tuần Không gate
- Added DOC-006 v0.1 as a research-only input specification.
- Sequence decision: resolve timestamp/calendar/day-boundary conventions and full Can Chi day derivation before freezing timestamp-based Tuần Không vectors.
- The six verified xun pairs may be tested separately as direct lookup vectors when the full day pillar is already trusted.
- Zi-hour boundary, timezone, lunar-calendar conversion, hidden-line and moving-line interactions remain unresolved; no implicit defaults.
- No Core Engine pseudocode or implementation authorization.
