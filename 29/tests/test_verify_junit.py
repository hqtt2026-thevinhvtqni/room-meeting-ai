import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
from verify_junit import parse_junit


def test_junit_nested_suites_count_leaf_cases_only(tmp_path):
    path = tmp_path / "junit.xml"
    path.write_text(
        '<testsuites tests="2" failures="0"><testsuite name="aggregate" tests="2" failures="0">'
        '<testsuite name="unit" tests="1" failures="0"><testcase name="a"/></testsuite>'
        '<testsuite name="contract" tests="1" failures="0"><testcase name="b"/></testsuite>'
        '</testsuite></testsuites>',
        encoding="utf-8",
    )
    result = parse_junit(path, 0)
    assert result["tests"] == 2
    assert result["verdict"] == "TEST_VERIFIED_CANDIDATE"


def test_junit_zero_tests_is_blocked(tmp_path):
    path = tmp_path / "empty.xml"
    path.write_text('<testsuites><testsuite name="empty" tests="0"/></testsuites>', encoding="utf-8")
    result = parse_junit(path, 0)
    assert result["verdict"] == "BLOCKED"


def test_junit_failure_is_test_failed(tmp_path):
    path = tmp_path / "failed.xml"
    path.write_text(
        '<testsuite tests="1" failures="1"><testcase name="a"><failure message="bad"/></testcase></testsuite>',
        encoding="utf-8",
    )
    result = parse_junit(path, 1)
    assert result["verdict"] == "TEST_FAILED"
    assert result["failures"] == 1


def test_junit_rejects_aggregate_and_leaf_double_count_shape(tmp_path):
    path = tmp_path / "bad.xml"
    path.write_text(
        '<testsuites><testsuite name="mixed" tests="1"><testcase name="a"/>'
        '<testsuite name="child" tests="1"><testcase name="b"/></testsuite>'
        '</testsuite></testsuites>',
        encoding="utf-8",
    )
    result = parse_junit(path, 0)
    assert result["verdict"] == "BLOCKED"
    assert "ambiguous" in result["detail"]


def test_junit_all_skipped_is_blocked(tmp_path):
    path = tmp_path / "skipped.xml"
    path.write_text(
        '<testsuite tests="1" failures="0" skipped="1"><testcase name="a"><skipped/></testcase></testsuite>',
        encoding="utf-8",
    )
    result = parse_junit(path, 0)
    assert result["executed"] == 0
    assert result["verdict"] == "BLOCKED"
