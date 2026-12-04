# DOC-009 — BLIND REVIEW PACKET FOR DOC-007 V0.1
Work: W130 — MTP-LH01
Status: REVIEW PACKET PREPARED / NOT SENT / NO REVIEW RESULT
Source artifact: DOC-007_XUN_KONG_DIRECT_LOOKUP_TEST_VECTORS_V0_1.json
Source version: V0.1 (verbatim copy below)

## Reviewer instructions (same text for both reviewers)
You are reviewing the supplied DOC-007 V0.1 JSON. Do not assume Xu's prior structural-audit conclusion is correct. Independently inspect all cases and calculate/check expected values yourself.

For every case_id, return exactly one verdict:
- PASS: expected input classification and expected output are internally correct for the explicitly stated scope.
- FAIL: a demonstrable error exists; state corrected result.
- AMBIGUOUS: the case cannot be judged because its contract, source convention, or expected behavior is insufficiently specified.

For each case include:
1. case_id
2. verdict
3. input as supplied
4. expected output/error as supplied
5. independently derived result
6. concise reasoning
7. check type: STRUCTURE / SEXAGENARY_CYCLE / XUN_MAPPING / INPUT_CONTRACT / SCOPE_CONTRACT / SOURCE_VERIFICATION
8. evidence basis: exact source locator if used, otherwise state "logic-only; no primary-source verification".

Review requirements:
- Inspect every case; do not sample.
- Check all 60 valid entries, the 5 invalid/incomplete entries, and all 3 out-of-scope entries.
- Verify all six xun groups and all six end-of-xun to next-xun transitions.
- Do not claim runtime execution unless an actual implementation was executed and evidence is provided.
- Do not treat an internally consistent generated sequence as primary-source proof.
- Do not silently repair expected values.
- Do not claim Golden Test approval. This is a candidate data review only.

Output:
A. Summary counts: PASS / FAIL / AMBIGUOUS.
B. Per-case verdict table covering every case_id exactly once.
C. Findings ranked by severity, with corrected values where applicable.
D. Source-verification gaps and scope limitations.
E. Reviewer identity/model, date, method, and whether any code was executed.

Independence protocol:
Reviewer A and Reviewer B must receive this same packet and instructions. Reviewer B must not see Reviewer A's report before submitting their own. Keep the two reports separate until both are complete.

## Immutable source JSON — copied verbatim from DOC-007 V0.1
The JSON below is the review target. Do not edit it in this packet.
```json
{
  "suite_id": "W130-TK-DIRECT-LOOKUP",
  "version": "0.1",
  "status": "CANDIDATE_ONLY_NOT_GOLDEN_NOT_EXECUTED",
  "scope": "Lookup of xun and empty branches from a supplied full sexagenary day pillar only; no timestamp/calendar conversion.",
  "source_basis": {
    "mapping": "DOC-005 V0.3; six-pair formula in 卜筮全書, 六甲空亡; TEXT VERIFIED — DIGITAL TRANSCRIPTION.",
    "limitation": "This dataset expands the six textual mappings across the 60-day cycle. It does not independently verify the sexagenary cycle algorithm, calendar conversion, or any school-specific interpretation."
  },
  "xun_mapping": [
    {
      "xun": "Giáp Tý",
      "empty_branches": [
        "Tuất",
        "Hợi"
      ]
    },
    {
      "xun": "Giáp Tuất",
      "empty_branches": [
        "Thân",
        "Dậu"
      ]
    },
    {
      "xun": "Giáp Thân",
      "empty_branches": [
        "Ngọ",
        "Mùi"
      ]
    },
    {
      "xun": "Giáp Ngọ",
      "empty_branches": [
        "Thìn",
        "Tỵ"
      ]
    },
    {
      "xun": "Giáp Thìn",
      "empty_branches": [
        "Dần",
        "Mão"
      ]
    },
    {
      "xun": "Giáp Dần",
      "empty_branches": [
        "Tý",
        "Sửu"
      ]
    }
  ],
  "valid_cases": [
    {
      "case_id": "TK_001",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 0,
      "input": {
        "day_can_chi": "Giáp Tý"
      },
      "expected_output": {
        "xun": "Giáp Tý",
        "empty_branches": [
          "Tuất",
          "Hợi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_002",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 1,
      "input": {
        "day_can_chi": "Ất Sửu"
      },
      "expected_output": {
        "xun": "Giáp Tý",
        "empty_branches": [
          "Tuất",
          "Hợi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_003",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 2,
      "input": {
        "day_can_chi": "Bính Dần"
      },
      "expected_output": {
        "xun": "Giáp Tý",
        "empty_branches": [
          "Tuất",
          "Hợi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_004",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 3,
      "input": {
        "day_can_chi": "Đinh Mão"
      },
      "expected_output": {
        "xun": "Giáp Tý",
        "empty_branches": [
          "Tuất",
          "Hợi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_005",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 4,
      "input": {
        "day_can_chi": "Mậu Thìn"
      },
      "expected_output": {
        "xun": "Giáp Tý",
        "empty_branches": [
          "Tuất",
          "Hợi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_006",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 5,
      "input": {
        "day_can_chi": "Kỷ Tỵ"
      },
      "expected_output": {
        "xun": "Giáp Tý",
        "empty_branches": [
          "Tuất",
          "Hợi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_007",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 6,
      "input": {
        "day_can_chi": "Canh Ngọ"
      },
      "expected_output": {
        "xun": "Giáp Tý",
        "empty_branches": [
          "Tuất",
          "Hợi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_008",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 7,
      "input": {
        "day_can_chi": "Tân Mùi"
      },
      "expected_output": {
        "xun": "Giáp Tý",
        "empty_branches": [
          "Tuất",
          "Hợi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_009",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 8,
      "input": {
        "day_can_chi": "Nhâm Thân"
      },
      "expected_output": {
        "xun": "Giáp Tý",
        "empty_branches": [
          "Tuất",
          "Hợi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_010",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 9,
      "input": {
        "day_can_chi": "Quý Dậu"
      },
      "expected_output": {
        "xun": "Giáp Tý",
        "empty_branches": [
          "Tuất",
          "Hợi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_011",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 10,
      "input": {
        "day_can_chi": "Giáp Tuất"
      },
      "expected_output": {
        "xun": "Giáp Tuất",
        "empty_branches": [
          "Thân",
          "Dậu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_012",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 11,
      "input": {
        "day_can_chi": "Ất Hợi"
      },
      "expected_output": {
        "xun": "Giáp Tuất",
        "empty_branches": [
          "Thân",
          "Dậu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_013",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 12,
      "input": {
        "day_can_chi": "Bính Tý"
      },
      "expected_output": {
        "xun": "Giáp Tuất",
        "empty_branches": [
          "Thân",
          "Dậu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_014",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 13,
      "input": {
        "day_can_chi": "Đinh Sửu"
      },
      "expected_output": {
        "xun": "Giáp Tuất",
        "empty_branches": [
          "Thân",
          "Dậu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_015",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 14,
      "input": {
        "day_can_chi": "Mậu Dần"
      },
      "expected_output": {
        "xun": "Giáp Tuất",
        "empty_branches": [
          "Thân",
          "Dậu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_016",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 15,
      "input": {
        "day_can_chi": "Kỷ Mão"
      },
      "expected_output": {
        "xun": "Giáp Tuất",
        "empty_branches": [
          "Thân",
          "Dậu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_017",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 16,
      "input": {
        "day_can_chi": "Canh Thìn"
      },
      "expected_output": {
        "xun": "Giáp Tuất",
        "empty_branches": [
          "Thân",
          "Dậu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_018",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 17,
      "input": {
        "day_can_chi": "Tân Tỵ"
      },
      "expected_output": {
        "xun": "Giáp Tuất",
        "empty_branches": [
          "Thân",
          "Dậu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_019",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 18,
      "input": {
        "day_can_chi": "Nhâm Ngọ"
      },
      "expected_output": {
        "xun": "Giáp Tuất",
        "empty_branches": [
          "Thân",
          "Dậu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_020",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 19,
      "input": {
        "day_can_chi": "Quý Mùi"
      },
      "expected_output": {
        "xun": "Giáp Tuất",
        "empty_branches": [
          "Thân",
          "Dậu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_021",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 20,
      "input": {
        "day_can_chi": "Giáp Thân"
      },
      "expected_output": {
        "xun": "Giáp Thân",
        "empty_branches": [
          "Ngọ",
          "Mùi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_022",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 21,
      "input": {
        "day_can_chi": "Ất Dậu"
      },
      "expected_output": {
        "xun": "Giáp Thân",
        "empty_branches": [
          "Ngọ",
          "Mùi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_023",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 22,
      "input": {
        "day_can_chi": "Bính Tuất"
      },
      "expected_output": {
        "xun": "Giáp Thân",
        "empty_branches": [
          "Ngọ",
          "Mùi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_024",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 23,
      "input": {
        "day_can_chi": "Đinh Hợi"
      },
      "expected_output": {
        "xun": "Giáp Thân",
        "empty_branches": [
          "Ngọ",
          "Mùi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_025",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 24,
      "input": {
        "day_can_chi": "Mậu Tý"
      },
      "expected_output": {
        "xun": "Giáp Thân",
        "empty_branches": [
          "Ngọ",
          "Mùi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_026",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 25,
      "input": {
        "day_can_chi": "Kỷ Sửu"
      },
      "expected_output": {
        "xun": "Giáp Thân",
        "empty_branches": [
          "Ngọ",
          "Mùi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_027",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 26,
      "input": {
        "day_can_chi": "Canh Dần"
      },
      "expected_output": {
        "xun": "Giáp Thân",
        "empty_branches": [
          "Ngọ",
          "Mùi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_028",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 27,
      "input": {
        "day_can_chi": "Tân Mão"
      },
      "expected_output": {
        "xun": "Giáp Thân",
        "empty_branches": [
          "Ngọ",
          "Mùi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_029",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 28,
      "input": {
        "day_can_chi": "Nhâm Thìn"
      },
      "expected_output": {
        "xun": "Giáp Thân",
        "empty_branches": [
          "Ngọ",
          "Mùi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_030",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 29,
      "input": {
        "day_can_chi": "Quý Tỵ"
      },
      "expected_output": {
        "xun": "Giáp Thân",
        "empty_branches": [
          "Ngọ",
          "Mùi"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_031",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 30,
      "input": {
        "day_can_chi": "Giáp Ngọ"
      },
      "expected_output": {
        "xun": "Giáp Ngọ",
        "empty_branches": [
          "Thìn",
          "Tỵ"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_032",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 31,
      "input": {
        "day_can_chi": "Ất Mùi"
      },
      "expected_output": {
        "xun": "Giáp Ngọ",
        "empty_branches": [
          "Thìn",
          "Tỵ"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_033",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 32,
      "input": {
        "day_can_chi": "Bính Thân"
      },
      "expected_output": {
        "xun": "Giáp Ngọ",
        "empty_branches": [
          "Thìn",
          "Tỵ"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_034",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 33,
      "input": {
        "day_can_chi": "Đinh Dậu"
      },
      "expected_output": {
        "xun": "Giáp Ngọ",
        "empty_branches": [
          "Thìn",
          "Tỵ"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_035",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 34,
      "input": {
        "day_can_chi": "Mậu Tuất"
      },
      "expected_output": {
        "xun": "Giáp Ngọ",
        "empty_branches": [
          "Thìn",
          "Tỵ"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_036",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 35,
      "input": {
        "day_can_chi": "Kỷ Hợi"
      },
      "expected_output": {
        "xun": "Giáp Ngọ",
        "empty_branches": [
          "Thìn",
          "Tỵ"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_037",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 36,
      "input": {
        "day_can_chi": "Canh Tý"
      },
      "expected_output": {
        "xun": "Giáp Ngọ",
        "empty_branches": [
          "Thìn",
          "Tỵ"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_038",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 37,
      "input": {
        "day_can_chi": "Tân Sửu"
      },
      "expected_output": {
        "xun": "Giáp Ngọ",
        "empty_branches": [
          "Thìn",
          "Tỵ"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_039",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 38,
      "input": {
        "day_can_chi": "Nhâm Dần"
      },
      "expected_output": {
        "xun": "Giáp Ngọ",
        "empty_branches": [
          "Thìn",
          "Tỵ"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_040",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 39,
      "input": {
        "day_can_chi": "Quý Mão"
      },
      "expected_output": {
        "xun": "Giáp Ngọ",
        "empty_branches": [
          "Thìn",
          "Tỵ"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_041",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 40,
      "input": {
        "day_can_chi": "Giáp Thìn"
      },
      "expected_output": {
        "xun": "Giáp Thìn",
        "empty_branches": [
          "Dần",
          "Mão"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_042",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 41,
      "input": {
        "day_can_chi": "Ất Tỵ"
      },
      "expected_output": {
        "xun": "Giáp Thìn",
        "empty_branches": [
          "Dần",
          "Mão"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_043",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 42,
      "input": {
        "day_can_chi": "Bính Ngọ"
      },
      "expected_output": {
        "xun": "Giáp Thìn",
        "empty_branches": [
          "Dần",
          "Mão"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_044",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 43,
      "input": {
        "day_can_chi": "Đinh Mùi"
      },
      "expected_output": {
        "xun": "Giáp Thìn",
        "empty_branches": [
          "Dần",
          "Mão"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_045",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 44,
      "input": {
        "day_can_chi": "Mậu Thân"
      },
      "expected_output": {
        "xun": "Giáp Thìn",
        "empty_branches": [
          "Dần",
          "Mão"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_046",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 45,
      "input": {
        "day_can_chi": "Kỷ Dậu"
      },
      "expected_output": {
        "xun": "Giáp Thìn",
        "empty_branches": [
          "Dần",
          "Mão"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_047",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 46,
      "input": {
        "day_can_chi": "Canh Tuất"
      },
      "expected_output": {
        "xun": "Giáp Thìn",
        "empty_branches": [
          "Dần",
          "Mão"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_048",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 47,
      "input": {
        "day_can_chi": "Tân Hợi"
      },
      "expected_output": {
        "xun": "Giáp Thìn",
        "empty_branches": [
          "Dần",
          "Mão"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_049",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 48,
      "input": {
        "day_can_chi": "Nhâm Tý"
      },
      "expected_output": {
        "xun": "Giáp Thìn",
        "empty_branches": [
          "Dần",
          "Mão"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_050",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 49,
      "input": {
        "day_can_chi": "Quý Sửu"
      },
      "expected_output": {
        "xun": "Giáp Thìn",
        "empty_branches": [
          "Dần",
          "Mão"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_051",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 50,
      "input": {
        "day_can_chi": "Giáp Dần"
      },
      "expected_output": {
        "xun": "Giáp Dần",
        "empty_branches": [
          "Tý",
          "Sửu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_052",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 51,
      "input": {
        "day_can_chi": "Ất Mão"
      },
      "expected_output": {
        "xun": "Giáp Dần",
        "empty_branches": [
          "Tý",
          "Sửu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_053",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 52,
      "input": {
        "day_can_chi": "Bính Thìn"
      },
      "expected_output": {
        "xun": "Giáp Dần",
        "empty_branches": [
          "Tý",
          "Sửu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_054",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 53,
      "input": {
        "day_can_chi": "Đinh Tỵ"
      },
      "expected_output": {
        "xun": "Giáp Dần",
        "empty_branches": [
          "Tý",
          "Sửu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_055",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 54,
      "input": {
        "day_can_chi": "Mậu Ngọ"
      },
      "expected_output": {
        "xun": "Giáp Dần",
        "empty_branches": [
          "Tý",
          "Sửu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_056",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 55,
      "input": {
        "day_can_chi": "Kỷ Mùi"
      },
      "expected_output": {
        "xun": "Giáp Dần",
        "empty_branches": [
          "Tý",
          "Sửu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_057",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 56,
      "input": {
        "day_can_chi": "Canh Thân"
      },
      "expected_output": {
        "xun": "Giáp Dần",
        "empty_branches": [
          "Tý",
          "Sửu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_058",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 57,
      "input": {
        "day_can_chi": "Tân Dậu"
      },
      "expected_output": {
        "xun": "Giáp Dần",
        "empty_branches": [
          "Tý",
          "Sửu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_059",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 58,
      "input": {
        "day_can_chi": "Nhâm Tuất"
      },
      "expected_output": {
        "xun": "Giáp Dần",
        "empty_branches": [
          "Tý",
          "Sửu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    },
    {
      "case_id": "TK_060",
      "class": "VALID_DIRECT_LOOKUP_CANDIDATE",
      "cycle_index": 59,
      "input": {
        "day_can_chi": "Quý Hợi"
      },
      "expected_output": {
        "xun": "Giáp Dần",
        "empty_branches": [
          "Tý",
          "Sửu"
        ]
      },
      "expected_status": "CANDIDATE_EXPECTED_NOT_YET_INDEPENDENTLY_SIGNED_OFF"
    }
  ],
  "invalid_and_incomplete_cases": [
    {
      "case_id": "TK_INV_001",
      "class": "INVALID_PAIR",
      "input": {
        "day_can_chi": "Giáp Sửu"
      },
      "expected_error": "INVALID_SEXAGENARY_PAIR"
    },
    {
      "case_id": "TK_INV_002",
      "class": "INVALID_PAIR",
      "input": {
        "day_can_chi": "Ất Tý"
      },
      "expected_error": "INVALID_SEXAGENARY_PAIR"
    },
    {
      "case_id": "TK_INV_003",
      "class": "INCOMPLETE",
      "input": {
        "day_branch": "Tý"
      },
      "expected_error": "INSUFFICIENT_FULL_DAY_PILLAR"
    },
    {
      "case_id": "TK_INV_004",
      "class": "MALFORMED",
      "input": {
        "day_can_chi": "Canh-??"
      },
      "expected_error": "MALFORMED_DAY_PILLAR"
    },
    {
      "case_id": "TK_INV_005",
      "class": "MISSING",
      "input": {},
      "expected_error": "MISSING_DAY_PILLAR"
    }
  ],
  "out_of_scope_cases": [
    {
      "case_id": "TK_OOS_001",
      "request": "Determine whether a moving line in a void branch is rescued or activated",
      "expected": "RULE_NOT_AVAILABLE_UNTIL_SOURCE_AND_PROFILE_APPROVED"
    },
    {
      "case_id": "TK_OOS_002",
      "request": "Determine the effect of a hidden/伏神 line in a void branch",
      "expected": "RULE_NOT_AVAILABLE_UNTIL_SOURCE_AND_PROFILE_APPROVED"
    },
    {
      "case_id": "TK_OOS_003",
      "request": "Apply Hóa Tiết judgement or strength penalty",
      "expected": "UNVERIFIED_RULE_NOT_APPLIED"
    }
  ],
  "execution_status": "NOT_RUN",
  "approval_status": "OWNER_APPROVAL_PENDING"
}
```
