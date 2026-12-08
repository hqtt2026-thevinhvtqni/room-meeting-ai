# Work 103 — Fact Specs V3 Adjudication Draft

- Document ID: DOC-066
- Date: 2026-12-08 (UTC+07)
- Producer: Vi | CODER / BUILD OWNER
- Basis: Ka independent adjudication DOC-063 §4; Fact Specs V2 (immutable); frozen corpus fixture EVAL_SET_CORPUS_V4_V3.json
- Status: **DRAFT — PARTIAL ROW DISPOSITIONS TRANSCRIBED; PENDING XU FREEZE / SOURCE ALIGNMENT; NOT A GATE LABEL SET**
- Related repair task pack: W103-WP-V4-01 (Sandbox instruction/reference only; Git remains the implementation source of truth)

## 1. Purpose and change boundary

Prepare a versioned Fact Specs V3 draft from the independent row dispositions recorded by Ka in DOC-063. The original Fact Specs V2 remains unchanged. This draft is report-only and is not a frozen, blind, or release-approved label set.

No changes are made to:
- benchmark fixture or expected-source labels;
- Qw label set V5;
- retrieval algorithm, operating threshold, or evaluation metric floors;
- Gate A/C status, production integration, or release authority.

## 2. Row dispositions

| Query | V2 state | V3 draft disposition | Basis / limitation |
|---|---|---|---|
| Q009 | SUPPORTED | SUPPORTED; record Ka independent disposition | Sales document explicitly assigns both confirmation steps to the sales employee. |
| Q015 | SUPPORTED | CONTRADICTED; move pattern to negation_patterns | Query asks whether direct storage access is permitted; architecture says MCP does not access storage directly. |
| Q020 | SUPPORTED | CONTRADICTED; move pattern to negation_patterns | Query asks whether lexical score is calibrated probability; architecture says it is not. |
| Q023 | SUPPORTED | CONTRADICTED; move pattern to negation_patterns | Query asks whether MCP errors may expose stack traces; security explicitly prohibits exposure. |
| Q037 | SUPPORTED | Retain as conditional, explicitly pending source alignment | Fixture expected source is 00_CORPUS/architecture.md, while matching text is in 03_ARCHITECTURE/RAG_RETRIEVAL_ARCHITECTURE.md. No alias is approved; DEBT-ES-08 remains open. |

The Q015/Q020/Q023 changes distinguish proposition polarity from the mere presence of a negative phrase in a source. Each row now declares a base proposition, query polarity, and pattern polarity. The query asks whether a prohibited action is allowed; the source prohibition therefore contradicts the positive proposition. Q050 is explicitly represented as a NEGATED query about the base proposition “RAG may store or return administrator passwords”; its negative-source pattern supports that negative query.

## 3. Dataset and regression test

- Draft dataset: `05_TEST/EVIDENCE_SUPPORT_FACT_SPECS_V3_DRAFT.json` (50 rows; V2 preserved), with `query_proposition`, `query_polarity`, base-pattern polarity, and explicit row adjudication fields (`initial_label`, `resolution`, `status`).
- Regression test: `05_TEST/test_fact_specs_v3_draft.py` validates the draft against the frozen fixture, checks the four Ka row dispositions, Q050 polarity, self-review rejection, required row fields, and Q037 pending source alignment.
- New Gate B runner input: `05_TEST/EVIDENCE_SUPPORT_DECISION_SET_V2_DRAFT.json` (13 rows; V1 preserved) adds explicit proposition/polarity and adjudication invariants. The default decision-set runner now targets this V2 DRAFT.
- Validation checks schema, semantics metadata and traceability only. It does not establish corpus freeze, blinding, retrieval quality, or Gate C approval.

## 4. F04–F06 implementation mapping

The authoritative W103-WP-V4-01 repair task pack explicitly defines F04–F06; implementation follows those definitions rather than the earlier speculative mapping in the first draft of this note:

- **F04 — proposition/polarity:** explicit base proposition and query polarity, with pattern polarity fixed relative to the base proposition. Q015/Q020/Q023 are positive propositions contradicted by negative source statements; Q050 is a negative query supported by a negative source statement.
- **F05 — adjudication invariants:** top-level and row-level status validation, required author/initial_label/resolution fields, reviewer distinct from author, and reviewer/resolution required for independently dispositioned rows. Rows without independent review remain explicitly pending.
- **F06 — value extraction:** capture group 1 and non-empty typed value_scope; no full-match fallback.

Q037/Q045 expected-source/citation alignment remains separate DEBT-ES-08 / Gate C work. This note does not claim Xu freeze approval, corpus freeze, or release acceptance.

## 5. Required next decisions

1. Xu reconciles the V3 draft and confirms any row-level amendments; no blind-label freeze is inferred from this build.
2. Ka independently verifies the V3 diff, polarity mapping, and row-level adjudication fields.
3. Xu provides corpus/blind-process/freeze attestation and byte-integrity evidence through the approved path.
4. DEBT-ES-08 must be resolved before any Gate C corpus-aligned PASS.
5. Vinh retains final acceptance authority.

— Vi | CODER / BUILD OWNER
