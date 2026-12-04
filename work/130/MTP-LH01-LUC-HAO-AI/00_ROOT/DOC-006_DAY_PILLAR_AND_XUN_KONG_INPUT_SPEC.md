# DOC-006 — DAY-PILLAR & XUN-KONG INPUT SPECIFICATION
Work: 130 — MTP-LH01
Owner: Vinh
Coordinator: Xu
Version: 0.1 — DRAFT / NOT APPROVED
Date: 2026-12-03

## 1. Purpose and boundary
Define the input contract and unresolved conventions required before deriving 旬空 (Tuần Không) from a calendar date/time. This document is a research specification only. It does not authorize production code, a canonical day-pillar algorithm, or a frozen ruleset.

## 2. Evidence already accepted
The six-pair formula is TEXT VERIFIED — DIGITAL TRANSCRIPTION in 卜筮全書, section 六甲空亡 (source page recorded in DOC-005 V0.3):
- 甲子旬中戌亥空
- 甲戌旬中申酉空
- 甲申旬中午未空
- 甲午旬中辰巳空
- 甲辰旬中寅卯空
- 甲寅旬中子丑空

This table maps a known sexagenary day (日柱 Can Chi ngày) to its xun and two void branches. It does NOT by itself define how a timestamp becomes a sexagenary day.

## 3. Proposed raw input contract — pending Owner approval
Required fields:
- input_timestamp: original timestamp, preserved without normalization loss.
- timezone: explicit IANA timezone or explicit UTC offset; never silently assume device/server timezone.
- calendar_basis: solar/Gregorian date or lunar-calendar date as actually supplied.
- date_source: named calendar/conversion source and version, if conversion is performed.
- location: optional; required only if the chosen convention needs local apparent/solar time.
- day_pillar_override: optional full sexagenary day supplied by a trusted/manual source, with provenance.
- boundary_profile_id: mandatory once a day-boundary convention is selected.

Derived fields must retain provenance:
- normalized_local_datetime
- resolved_day_boundary
- day_pillar (full stem-branch, not branch alone)
- xun_start
- empty_branches
- derivation_trace / source_version

No derived value may overwrite the original timestamp or user-supplied calendar input.

## 4. Unresolved convention questions — do not guess
A. Day boundary:
- Does the selected school roll the day at 23:00 (early Zi hour), at 00:00 civil midnight, or another explicitly documented boundary?
- Is the convention identical for all casting methods, or profile-specific?

B. Zi hour:
- Is 子初/子正 distinction required?
- If a timestamp falls within the disputed Zi-hour interval, should the result be profile-dependent, require confirmation, or return unresolved/null?

C. Timezone and solar-time handling:
- Use the stated civil timezone by default only after Owner approves the convention.
- Determine whether apparent solar time is required by the selected school/source; do not introduce it by assumption.
- Define daylight-saving handling for any future non-Vietnam timezone use.

D. Calendar basis:
- Distinguish conversion of a lunar date from direct Gregorian timestamp input.
- Record leap lunar month explicitly.
- Specify which calendar library/source and version is authoritative if conversion is supported.
- Never infer a lunar date from an incomplete date string.

E. Manual day-pillar input:
- Validate full stem-branch pair against the 60-day cycle.
- Do not accept a day branch alone as sufficient to derive 旬空.
- Preserve source/provenance and distinguish manually supplied from algorithmically derived values.

## 5. Null and error semantics
- null = unknown, ambiguous, unsupported, or insufficient evidence; never reinterpret as false.
- Invalid sexagenary pair => validation error.
- Missing timezone where timestamp interpretation depends on it => unresolved input.
- Ambiguous boundary interval without approved profile => unresolved day_pillar and empty_branches.
- Unsupported calendar conversion => return unsupported, do not approximate.
- Never silently choose a convention to force a result.

## 6. Candidate test-vector classes (not yet golden / not approved)
Class A — direct lookup vectors:
Given a trusted full day pillar, verify the six mappings in Section 2. These test only the lookup table, not timestamp-to-day-pillar derivation.

Class B — cycle-boundary vectors:
Test day immediately before and after each xun transition in the 60-day cycle. Expected xun membership must be generated from an independently approved sexagenary-cycle reference. Until that reference is sourced and approved, expected outputs remain pending.

Class C — time-boundary vectors:
For timestamps immediately before, at, and after the chosen day-boundary and Zi-hour boundary, compare each explicitly selected convention profile. Do not assign expected values until Owner approves the convention and the source supports it.

Class D — invalid/underspecified vectors:
- day branch without stem => reject as insufficient input.
- invalid stem-branch combination => reject.
- missing/ambiguous timezone => unresolved.
- lunar date with missing leap-month indicator where needed => unresolved.
- timestamp in disputed Zi interval without profile => unresolved.
- unsupported Hóa Tiết judgement => not applicable / rule unavailable, not false.

## 7. Tuần Không interaction scope
The six-pair table identifies the two branches void for the day xun. It does not by itself settle:
- whether a void moving line is filled, emerged, or otherwise modified;
- treatment of hidden/伏神 lines in void branches;
- whether month/day clash, combination, movement, or transformation rescues or changes a void condition;
- differences among source schools and interpretation profiles.
These are separate rules requiring exact source passages, contextual review, and Owner approval. Core output should initially expose only the neutral lookup result and provenance.

## 8. Edition verification work
For 卜筮全書, 卜筮正宗, and 增刪卜易, capture:
- exact catalogue/item identifier and repository;
- editor/author attribution as recorded by that catalogue;
- edition/printing metadata;
- scan/image of the relevant page/leaf where available;
- juan, chapter, page/leaf/column locator;
- transcription-to-scan comparison notes.
A digital text page alone remains TEXT VERIFIED — DIGITAL TRANSCRIPTION, not EDITION VERIFIED.

## 9. Exit criteria before freezing this specification
1. Owner selects or explicitly defers day-boundary and Zi-hour convention.
2. Calendar basis and timezone policy are approved.
3. A traceable, independently checked day-pillar derivation source/algorithm is supplied.
4. All six xun mappings and 60-day transition tests have independently calculated expected values.
5. Invalid, ambiguous and unsupported inputs have explicit expected outcomes.
6. Interactions with moving/hidden lines remain excluded unless separately source-verified.
7. Owner approves this specification and associated golden vectors.

## 10. Current decision
Status: DRAFT / RESEARCH ONLY.
Ruleset: NOT FROZEN.
Core Engine pseudocode/implementation: NOT AUTHORIZED.


## 11. Independent review — DeepSeek DOC-006 V0.1 comments (Xu disposition)
Date: 2026-12-03
Status: REVIEWED — PARTIAL ACCEPTANCE; NO CONVENTION FROZEN.

Accepted as useful design considerations:
- Keep timezone explicit and preserve the original timestamp.
- Model Zi-hour/day-boundary handling as an explicit convention profile rather than hidden application logic.
- Separate day-pillar lookup from timestamp-to-day-pillar conversion.
- Keep calendar/solar-term calculations separate from the six-pair Tuần Không lookup.
- Surface ambiguity and provenance in structured output rather than allowing the LLM to silently repair it.

Corrections / limits:
1. No default UTC+7 is approved. UTC+7 may be a user-selected profile for a Vietnam-local event, but the system must use the event's explicitly supplied timezone. It must not infer the event timezone from server, device, or Owner location.
2. No evidence was supplied to establish that all Lục Hào traditions universally require True Solar Time. Apparent solar time is therefore an optional, source/profile-dependent input, not a default requirement.
3. EARLY/LATE are useful candidate labels, but DeepSeek's claim that LATE is recommended for “Lục Hào cổ điển” is not accepted without a precise source, edition, chapter and contextual quotation. No default is selected.
4. The sample JSON status PASS is premature. These are expected candidate vectors, not executed tests and not Owner-approved Golden Test Vectors. Use CANDIDATE / NOT_RUN until implementation or an independent manual oracle has checked them.
5. Month branch by solar terms is a separate rule family (月建 / 節氣). It must not be inserted into the day-pillar / Tuần Không lookup gate. Track it separately in P2 with source and boundary requirements.
6. Warning TY_HOUR_AMBIGUITY is appropriate only when the timestamp is within a disputed interval and more than one convention is genuinely in scope. If no convention profile is selected, return unresolved day_pillar/empty_branches; do not calculate with an arbitrary default and merely append a warning.
7. The proposed timestamp_to_day_can_chi function remains unauthorized until calendar/time conventions and independent expected vectors are approved.

## 12. Direct lookup test-vector artifact
Created DOC-007_XUN_KONG_DIRECT_LOOKUP_TEST_VECTORS_V0_1.json:
- 60 valid cycle-day candidates, covering all six xun groups and all ten days within each group.
- 5 invalid / incomplete input candidates.
- 3 out-of-scope rule requests for moving lines, hidden lines and Hóa Tiết.
- Dataset status: CANDIDATE ONLY / NOT GOLDEN / NOT EXECUTED.
- The 60-day expansion is derived from the verified six-pair table plus the conventional 60-position sexagenary cycle enumeration; it still requires independent reviewer confirmation before being called a Golden suite.

Current gate:
- Six-pair textual mapping: TEXT VERIFIED — DIGITAL TRANSCRIPTION.
- DOC-007: CREATED / READBACK PENDING.
- Timestamp/day-pillar convention: NOT DECIDED.
- Ruleset: NOT FROZEN.
- Core Engine pseudocode / implementation: NOT AUTHORIZED.


## 13. DOC-007 readback verification
- Sandbox readback: SUCCESS.
- JSON parse: SUCCESS.
- Valid candidate count: 60 (TK_001 through TK_060).
- Invalid/incomplete candidate count: 5.
- Out-of-scope candidate count: 3.
- Total unique case IDs: 68.
- Execution: NOT RUN. This confirms artifact integrity and structure only; it is not a test PASS and does not independently validate every expected result.
- Updated artifact state: CREATED / READBACK VERIFIED; NOT EXECUTED; OWNER APPROVAL PENDING.
