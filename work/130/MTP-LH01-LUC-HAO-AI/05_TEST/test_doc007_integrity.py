import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "00_ROOT" / "DOC-007_XUN_KONG_DIRECT_LOOKUP_TEST_VECTORS_V0_1.json"

STEMS = ["Giáp", "Ất", "Bính", "Đinh", "Mậu", "Kỷ", "Canh", "Tân", "Nhâm", "Quý"]
BRANCHES = ["Tý", "Sửu", "Dần", "Mão", "Thìn", "Tỵ", "Ngọ", "Mùi", "Thân", "Dậu", "Tuất", "Hợi"]
XUNS = [
    ("Giáp Tý", ["Tuất", "Hợi"]),
    ("Giáp Tuất", ["Thân", "Dậu"]),
    ("Giáp Thân", ["Ngọ", "Mùi"]),
    ("Giáp Ngọ", ["Thìn", "Tỵ"]),
    ("Giáp Thìn", ["Dần", "Mão"]),
    ("Giáp Dần", ["Tý", "Sửu"]),
]


@pytest.fixture(scope="module")
def dataset():
    with DATA_FILE.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def sexagenary_cycle():
    return [f"{STEMS[i % 10]} {BRANCHES[i % 12]}" for i in range(60)]


def test_dataset_has_expected_suite_identity_and_scope(dataset):
    assert dataset["suite_id"] == "W130-TK-DIRECT-LOOKUP"
    assert dataset["version"] == "0.1"
    assert "supplied full sexagenary day pillar only" in dataset["scope"]


def test_dataset_contains_60_valid_5_invalid_and_3_out_of_scope_cases(dataset):
    valid = dataset["valid_cases"]
    invalid = dataset["invalid_and_incomplete_cases"]
    out_of_scope = dataset["out_of_scope_cases"]
    assert (len(valid), len(invalid), len(out_of_scope)) == (60, 5, 3)
    ids = [case["case_id"] for case in valid + invalid + out_of_scope]
    assert len(ids) == len(set(ids)) == 68


@pytest.mark.parametrize("index", range(60))
def test_each_valid_vector_matches_cycle_xun_and_empty_branches(dataset, index):
    case = dataset["valid_cases"][index]
    xun_name, empty_branches = XUNS[index // 10]
    assert case["cycle_index"] == index
    assert case["input"]["day_can_chi"] == sexagenary_cycle()[index]
    assert case["expected_output"]["xun"] == xun_name
    assert case["expected_output"]["empty_branches"] == empty_branches


def test_all_six_xun_boundary_transitions_are_present(dataset):
    cycle = sexagenary_cycle()
    for xun_index in range(6):
        first_index = xun_index * 10
        last_index = first_index + 9
        assert dataset["valid_cases"][first_index]["input"]["day_can_chi"] == cycle[first_index]
        assert dataset["valid_cases"][last_index]["input"]["day_can_chi"] == cycle[last_index]
        assert dataset["valid_cases"][last_index]["expected_output"]["xun"] == XUNS[xun_index][0]
        next_case = dataset["valid_cases"][(last_index + 1) % 60]
        assert next_case["expected_output"]["xun"] == XUNS[(xun_index + 1) % 6][0]


def test_invalid_and_incomplete_cases_keep_distinct_expected_errors(dataset):
    cases = {case["case_id"]: case["expected_error"] for case in dataset["invalid_and_incomplete_cases"]}
    assert cases == {
        "TK_INV_001": "INVALID_SEXAGENARY_PAIR",
        "TK_INV_002": "INVALID_SEXAGENARY_PAIR",
        "TK_INV_003": "INSUFFICIENT_FULL_DAY_PILLAR",
        "TK_INV_004": "MALFORMED_DAY_PILLAR",
        "TK_INV_005": "MISSING_DAY_PILLAR",
    }


def test_out_of_scope_requests_fail_closed(dataset):
    cases = {case["case_id"]: case["expected"] for case in dataset["out_of_scope_cases"]}
    assert cases == {
        "TK_OOS_001": "RULE_NOT_AVAILABLE_UNTIL_SOURCE_AND_PROFILE_APPROVED",
        "TK_OOS_002": "RULE_NOT_AVAILABLE_UNTIL_SOURCE_AND_PROFILE_APPROVED",
        "TK_OOS_003": "UNVERIFIED_RULE_NOT_APPLIED",
    }
