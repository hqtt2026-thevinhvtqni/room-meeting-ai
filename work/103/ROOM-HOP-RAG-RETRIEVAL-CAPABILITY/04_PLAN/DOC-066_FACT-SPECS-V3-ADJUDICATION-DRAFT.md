# Work 103 — Fact Specs V3 Adjudication Draft

- Document ID: DOC-066
- Date: 2026-12-08 (UTC+07)
- Producer: Vi | CODER / BUILD OWNER
- Basis: Ka independent adjudication DOC-063 §4; Fact Specs V2 (immutable); frozen corpus fixture EVAL_SET_CORPUS_V4_V3.json
- Status: **DRAFT — PARTIAL ROW DISPOSITIONS TRANSCRIBED; PENDING XU FREEZE / SOURCE ALIGNMENT; NOT A GATE LABEL SET**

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

The Q015/Q020/Q023 changes distinguish proposition polarity from the mere presence of a negative phrase in a source. The query asks whether a prohibited action is allowed; the source prohibition therefore contradicts the proposition.

## 3. Dataset and regression test

- Draft dataset: 05_TEST/EVIDENCE_SUPPORT_FACT_SPECS_V3_DRAFT.json (50 rows; V2 preserved).
- Regression test: 05_TEST/test_fact_specs_v3_draft.py.
- The test validates the draft against the frozen fixture, confirms the four Ka row dispositions, and ensures Q037 remains pending.
- This validation checks schema and traceability only. It does not establish corpus freeze, blinding, retrieval quality, or Gate C approval.

## 4. Finding mapping caveat

DOC-063 independently confirms the five row findings above. The separate Xu handoff's F04–F06 labels were not independently mapped in the Git source available to Vi. The candidate mapping (F04 = Q015/Q020/Q023 polarity; F05 = Q037 source alignment; F06 = Q009 role correction) is consistent with DOC-063 but MUST remain a candidate until Xu confirms that these are the intended F04–F06. Vi does not claim Xu approval.

## 5. Required next decisions

1. Xu confirms or corrects the F04–F06 mapping and approves/amends the V3 draft.
2. Ka independently verifies the V3 diff and row-level adjudication fields.
3. Xu provides corpus/blind-process/freeze attestation and byte-integrity evidence through the approved path.
4. DEBT-ES-08 must be resolved before any Gate C corpus-aligned PASS.
5. Vinh retains final acceptance authority.

— Vi | CODER / BUILD OWNER
