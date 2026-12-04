# DOC-008 — DOC-007 STRUCTURAL REVIEW & RECONCILIATION
Work: 130 — MTP-LH01
Version: 0.1
Date: 2026-12-03
Status: INTERNAL STRUCTURAL REVIEW COMPLETE / EXTERNAL INDEPENDENT REVIEW PENDING / OWNER APPROVAL PENDING

## 1. Purpose and scope
This report records Xu's direct readback and deterministic structural audit of DOC-007_XUN_KONG_DIRECT_LOOKUP_TEST_VECTORS_V0_1.json. It does not claim an external reviewer executed or inspected the JSON line by line. DeepSeek explicitly stated it did not have the actual JSON and therefore supplied review criteria and a logic-level checklist only. Kha supplied additional boundary and error-contract review points.

## 2. Direct artifact integrity
- Sandbox readback: successful.
- JSON parse: successful.
- Suite ID: W130-TK-DIRECT-LOOKUP.
- Declared status: CANDIDATE_ONLY_NOT_GOLDEN_NOT_EXECUTED.
- Counts: 60 valid direct-lookup candidates; 5 invalid/incomplete cases; 3 out-of-scope cases; 68 total unique case IDs.
- Execution status: NOT_RUN.
- Approval status: OWNER_APPROVAL_PENDING.

## 3. Layer 1 — Sexagenary Cycle structural audit
Xu independently generated the conventional 60-position sequence by advancing the ten Heavenly Stems and twelve Earthly Branches in lockstep from Giáp Tý, and compared every candidate's cycle_index and input pair against that sequence.
Result: 60/60 inputs match expected sequence; no mismatch detected.
Scope limitation: this is an internal mathematical/structural consistency check. It is not independent primary-source verification of the historical/calendar convention or an executed implementation test.

## 4. Layer 2 — Xun Kong mapping audit
All 60 candidate outputs were compared against the six mapping groups recorded in the JSON. Every case maps to the expected group and empty-branch pair.
Result: 60/60 mapping assignments internally consistent.

## 5. Six xun-boundary transitions
| Boundary | Last day | Next first day | Next xun | Next empty branches | Result |
|---|---|---|---|---|---|
| 1 | Quý Dậu | Giáp Tuất | Giáp Tuất | Thân, Dậu | MATCH |
| 2 | Quý Mùi | Giáp Thân | Giáp Thân | Ngọ, Mùi | MATCH |
| 3 | Quý Tỵ | Giáp Ngọ | Giáp Ngọ | Thìn, Tỵ | MATCH |
| 4 | Quý Mão | Giáp Thìn | Giáp Thìn | Dần, Mão | MATCH |
| 5 | Quý Sửu | Giáp Dần | Giáp Dần | Tý, Sửu | MATCH |
| 6 | Quý Hợi | Giáp Tý | Giáp Tý | Tuất, Hợi | MATCH |

Result: 6/6 boundary transitions match the six-pair mapping already classified in DOC-005 as TEXT VERIFIED — DIGITAL TRANSCRIPTION. This does not upgrade that source status to EDITION VERIFIED or RULESET APPROVED.

## 6. Invalid and incomplete input cases
- TK_INV_001 Giáp Sửu -> INVALID_SEXAGENARY_PAIR.
- TK_INV_002 Ất Tý -> INVALID_SEXAGENARY_PAIR.
- TK_INV_003 branch-only input -> INSUFFICIENT_FULL_DAY_PILLAR.
- TK_INV_004 malformed pair -> MALFORMED_DAY_PILLAR.
- TK_INV_005 missing field -> MISSING_DAY_PILLAR.
Disposition: the five cases are separated sensibly between invalid pair validation and incomplete/malformed input contract. DOC-007 does not yet define a formal layer-by-layer execution trace, and no runtime validation has been executed.

## 7. Out-of-scope contract — required refinement
Current expected values are descriptive strings:
- TK_OOS_001 moving line in void branch -> RULE_NOT_AVAILABLE_UNTIL_SOURCE_AND_PROFILE_APPROVED.
- TK_OOS_002 hidden/伏神 line in void branch -> RULE_NOT_AVAILABLE_UNTIL_SOURCE_AND_PROFILE_APPROVED.
- TK_OOS_003 Hóa Tiết judgement/strength penalty -> UNVERIFIED_RULE_NOT_APPLIED.

These correctly avoid speculative interpretation, but are not yet a uniform structured error contract. Recommended candidate schema for a future revision:
- status: REJECTED
- error_code: OUT_OF_SCOPE or UNVERIFIED_RULE
- rule_id: stable identifier where applicable
- explanation: human-readable reason
- source_profile_required: true
No schema change is authorized by this report; DOC-007 V0.1 remains unchanged pending review/approval.

## 8. Reviewer evidence and attribution
- Kha: supplied review observations and six-boundary checklist; no claim of direct file inspection or test execution is recorded.
- DeepSeek: supplied a logic-level review plan and six-boundary table; explicitly stated the actual JSON was not available, so no line-by-line review was performed.
- Xu: performed direct Sandbox readback and internal deterministic comparison described in Sections 2–7.
- Independent reviewer sign-off: PENDING.
Therefore the artifact has an internal structural audit, not a completed two-reviewer independent audit.

## 9. Disposition
- Structural sequence consistency: INTERNAL CHECK COMPLETE.
- Six xun boundary consistency: INTERNAL CHECK COMPLETE.
- Invalid/incomplete case design: REVIEWED, runtime behavior NOT TESTED.
- Out-of-scope structured error contract: REFINEMENT REQUIRED.
- Primary-source status for six-pair table: unchanged; TEXT VERIFIED — DIGITAL TRANSCRIPTION.
- DOC-007 status remains CANDIDATE ONLY / NOT GOLDEN / NOT EXECUTED.
- Owner approval: PENDING.
- Core Engine pseudocode and implementation: NOT AUTHORIZED.

## 10. Next gates
1. Provide DOC-007 JSON content to DeepSeek and a genuinely separate reviewer for line-by-line review; record their actual responses and evidence.
2. Revise a new DOC-007 version only after review, including structured out-of-scope rejection fields and explicit validation-layer expectations.
3. Obtain independent confirmation of the 60-cycle sequence convention/source basis.
4. Run the candidate suite against a separately implemented validator only after test harness authorization; report actual output, not inferred PASS.
5. Submit the reconciled candidate suite to Vinh for Golden Test approval.


## Addendum — DeepSeek response and reviewer handoff design — 2026-12-03

### A. DeepSeek response assessment
DeepSeek has now explicitly requested the actual DOC-007 JSON and has not yet performed line-by-line review. Its current response is a proposed review plan and error taxonomy, not a review result. No PASS/FAIL/AMBIGUOUS case verdict is attributable to DeepSeek yet.
DeepSeek's proposed historical-source leads (漢書·律曆志; 淮南子·天文訓) and proposed quotation are leads only. The quotation is not accepted as exact source text until located, transcribed and checked against a cited passage/edition.

### B. Xu's recommended error taxonomy for reviewer alignment
Keep the existing five invalid/incomplete case distinctions; do not collapse them into one generic INVALID_INPUT_FORMAT:
- INVALID_SEXAGENARY_PAIR — syntactically recognized stem/branch pair but invalid parity/position.
- INSUFFICIENT_FULL_DAY_PILLAR — branch-only input; full day pillar required.
- MALFORMED_DAY_PILLAR — malformed or unrecognized representation.
- MISSING_DAY_PILLAR — required field absent.
For unsupported or unapproved rule requests:
- OUT_OF_SCOPE — operation is outside the currently defined interface/feature scope.
- UNVERIFIED_RULE — operation depends on a candidate rule whose source/profile has not been approved.
Potential refinement: if a valid pillar is supplied in the wrong semantic field (e.g. month pillar passed where day pillar is required), use INPUT_SCOPE_MISMATCH rather than INVALID_SEXAGENARY_PAIR.
These are candidate contract recommendations only. Do not retrofit DOC-007 V0.1 or claim schema acceptance until Owner approval and a new version are authorized.

### C. Current three out-of-scope case classification proposal
- TK_OOS_001 moving line void interaction: REJECTED / UNVERIFIED_RULE (the interaction is a known research question, but its rule is not approved).
- TK_OOS_002 hidden/伏神 line void interaction: REJECTED / UNVERIFIED_RULE.
- TK_OOS_003 Hóa Tiết judgement/strength penalty: REJECTED / UNVERIFIED_RULE.
If the product contract treats all three as unsupported operations, an outer disposition may be OUT_OF_SCOPE while preserving UNVERIFIED_RULE as the reason code. Do not conflate the two dimensions.

### D. Line-by-line reviewer packet requirements
Both reviewers must receive the identical byte-for-byte DOC-007 V0.1 JSON and the same review instructions. Reviewer B must not see Reviewer A's report before submitting their own.
For each case_id, return exactly one of PASS / FAIL / AMBIGUOUS, with:
- observed input and expected output/error copied from the case;
- reviewer-calculated result;
- specific mismatch or reason for ambiguity;
- whether the judgment checks data structure, cycle convention, mapping source, or runtime behavior;
- source/citation or explicit "logic-only; no primary-source verification".
Reviewers must not claim runtime execution unless they actually ran an implementation and provide execution evidence. A review of expected JSON values is not execution.
No actual reviewer contact or delivery is recorded in this addendum. The Sandbox file is the authoritative source artifact to be supplied to reviewers.

### E. Golden Test acceptance scope, if later approved
Limit any first approval to:
"Sexagenary Cycle input validation + Xun Kong direct lookup for a supplied, already-determined full day pillar."
Explicit exclusions: timestamp-to-day-pillar conversion, timezone, Zi-hour boundary, true solar time, calendar conversion, month pillar/solar terms, moving/hidden line effects, Hóa Tiết, and school-specific judgement.
Such approval would not approve the complete Lục Hào ruleset or full Timestamp to Day Pillar algorithm.


## Review packet preparation update — 2026-12-03
- Created DOC-009_DOC007_V0_1_BLIND_REVIEW_PACKET.md with reviewer instructions and a verbatim embedded copy of DOC-007 V0.1.
- Readback succeeded; embedded JSON parsed successfully; counts verified: 60 + 5 + 3 = 68 cases, 68 unique case IDs.
- Packet status: PREPARED / NOT SENT. No external reviewer has been contacted or given the packet through this runtime.
- Use the exact same DOC-009 packet for both reviewers. Reviewer B must not see Reviewer A's report before submitting.
- DOC-007 V0.1 remains unchanged, CANDIDATE ONLY / NOT GOLDEN / NOT EXECUTED.


## Kha (Gemini) — Source & Acceptance Audit: Xu's independent disposition
Date: 2026-12-03
Evidence status: reviewer report received as user-provided text; no claim that Kha directly inspected DOC-007 or DOC-009.

### Accepted as useful findings
- Correctly separates LOGIC VERIFIED, TEXT VERIFIED, and RUNTIME EXECUTED.
- Correctly warns that arithmetic consistency of a generated 60-pair cycle is not, by itself, primary-source verification.
- Correctly identifies normalization, typed input-contract validation, structured error codes, timestamp-to-day-pillar conversion, and school/profile differences as risks or future test areas.
- Golden Test should require explicit immutable inputs/expected outputs, scoped layer responsibility, independent verification, and actual runtime evidence for claims about executable behavior.

### Corrections required
1. Kha lists Bǐng-Chén (丙辰) and Wù-Wǔ (戊午) as invalid parity examples. Both are valid sexagenary pairs: 丙 and 辰 are yang; 戊 and 午 are yang. Jiǎ-Chǒu (甲丑) is invalid because 甲 is yang and 丑 is yin. Do not copy Kha's two incorrect examples into test data.
2. Kha describes days 9–10 of a ten-day xun as the two days falling in Xun Kong. This is incorrect. Xun Kong identifies the two earthly branches absent from the ten-day xun. For 甲子旬, the ten days are 甲子 through 癸酉; the absent branches are 戌 and 亥. The 9th and 10th days are 申 and 酉, not the void branches. Boundary tests should explicitly check the xun's first and last included day, the two absent branches, and transition from 癸亥 to the next 甲子 xun as applicable; do not label days 9–10 as void.
3. The report's source section explicitly states that Kha did not directly inspect the Chinese source text. Therefore it is a source-audit proposal/checklist, not independent TEXT VERIFIED evidence. Existing DOC-005 evidence remains the current basis and scope limits; no source status is upgraded by this report.
4. The report is based on the described 68-case inventory, not demonstrated line-by-line inspection of the actual JSON. Treat the proposed coverage gaps as candidate additions, not proven omissions, until checked against the exact DOC-007 file.
5. The statement that the 60-cycle follows BCNN(10,12)=60 is a valid mathematical explanation of the cycle length when paired with the parity-compatible stepping rule, but BCNN alone does not establish the historical/textual authority of the convention.

### Disposition
- Reviewer contribution: ACCEPTED WITH CORRECTIONS / CHECKLIST-LEVEL.
- No line-by-line DOC-007 review evidenced.
- No primary-source status upgraded.
- No runtime execution evidenced.
- No DOC-007 V0.1 mutation authorized.
- Candidate future test additions: input normalization and type contract; explicit branch-absence assertions; structured error-code contract; fail-closed out-of-scope requests. Add only after checking exact existing coverage and Owner approval.
- DOC-007 remains CANDIDATE ONLY / NOT GOLDEN / NOT EXECUTED.


## DeepSeek (De) — Audit framework received; dataset not yet received
Date: 2026-12-03
Evidence status: user-provided reviewer message. De explicitly states it has not received DOC-007/DOC-009 JSON and has not performed the 68-case audit.

### Disposition
- The request for the exact JSON is legitimate. DOC-009 in the ROOM-HOP Sandbox is not automatically transmitted into De's separate chat context.
- De's message is an audit plan and mock demonstration only; it is NOT a 68-case review, NOT runtime execution, and NOT reviewer sign-off.
- Do not record any case as reviewed by De.

### Errors in De's mock illustration
1. De labels the example Tân Hợi as TK_004. In the actual DOC-007 V0.1 JSON, TK_004 is Đinh Mão; Tân Hợi is TK_048. This is a case-ID/data mismatch in the mock table.
2. De's example error case uses placeholder ID ERR_05 and expected error INVALID_INPUT_FORMAT. The actual DOC-007 IDs use TK_INV_001 through TK_INV_005; TK_INV_001 expects INVALID_SEXAGENARY_PAIR. The mock is illustrative only and must not be copied as actual test evidence.
3. De's sample TK_001 mapping is consistent with DOC-007, but one correct mock row does not establish review of the dataset.

### Handoff requirement
- Provide De the exact byte-identical DOC-007 V0.1 JSON (or DOC-009 with its embedded JSON) as an attachment or pasted content in De's own session.
- Ask De to return all 68 actual IDs exactly as present, with independent expected results, evidence, and explicit distinction between logic inspection and code execution.
- Reviewer B/Kha's report remains separate; no cross-review contamination is claimed.

### Current W130 status
- DOC-007 V0.1 unchanged.
- De: WAITING_FOR_EXACT_JSON / NOT_REVIEWED.
- Kha: CHECKLIST_LEVEL / ACCEPTED_WITH_CORRECTIONS.
- DOC-007 remains CANDIDATE ONLY / NOT GOLDEN / NOT EXECUTED.


## DeepSeek Reviewer Report — DOC-007 V0.1 (68 cases)

**Reviewer statement received from Owner-provided DeepSeek report.** DeepSeek reports a line-by-line review of all 68 case IDs, with 68/68 PASS at logic/specification level, 0 FAIL, 0 REVIEW REQUIRED. It explicitly declares TEXT VERIFIED = NONE and RUNTIME EXECUTED = NONE, and leaves DOC-007 at CANDIDATE_ONLY_NOT_GOLDEN_NOT_EXECUTED.

### Xu independent reconciliation against the attached DOC-007 JSON

Xu inspected the actual attached JSON payload (26,532 UTF-8 bytes), not a descriptive summary:
- 60 valid direct-lookup cases present; 5 invalid/incomplete cases; 3 out-of-scope cases.
- 68 unique case IDs.
- Independently generated the 60-position stem/branch sequence and checked every case:
  - 60/60 input Can Chi positions match the sexagenary sequence.
  - 60/60 Xun labels match.
  - 60/60 empty-branch pairs match.
  - 6/6 xun boundary transitions match.
- TK_048 is Tân Hợi -> Giáp Thìn -> Dần/Mão, as reported.
- The 5 invalid/incomplete cases' expected error labels are consistent with their supplied input categories.
- The 3 OOS expected values are consistent with the current fail-closed research policy. This is a specification-level review, not an executed system response.

### Disposition

**ACCEPTED AS INDEPENDENT LOGIC REVIEW — WITH SCOPE LIMITS.**

The DeepSeek report is accepted as a second reviewer report for the submitted DOC-007 V0.1 case inventory. Xu's own JSON reconciliation independently confirms the 60 valid vector mappings and the 68 unique IDs.

Important limits:
1. DeepSeek's phrase "68/68 PASS" is retained as the reviewer's reported result, but W130 records the dimensions separately:
   - 60 valid cases: LOGIC REVIEWED; Xu independently reconciled all 60 mappings.
   - 5 invalid/incomplete cases: input/error-contract consistency reviewed; not runtime behavior.
   - 3 OOS cases: fail-closed expected-policy reviewed; not runtime behavior.
2. This does not constitute RUNTIME EXECUTED.
3. This does not constitute new TEXT VERIFIED or EDlTION VERIFIED evidence. The existing DOC-005 V0.3 evidence scope is unchanged.
4. This does not independently validate timestamp-to-day-pillar conversion, calendar conversion, Zi-hour boundary conventions, moving-line void effects, hidden-line effects, or Hóa Tiết rules.
5. No source/ruleset freeze is authorized by this report.

**W130 status:** DOC-007 V0.1 remains CANDIDATE ONLY / NOT GOLDEN / NOT EXECUTED. Do not alter its source JSON based on reviewer approval. DOC-007 V0.2 is not yet authorized; only propose it if a concrete schema/test improvement is identified and Owner approves.


### Typographical correction
The phrase in the preceding disposition should read **EDITION VERIFIED**. No edition verification is claimed.
