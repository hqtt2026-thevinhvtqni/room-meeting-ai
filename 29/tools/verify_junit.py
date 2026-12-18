"""Validate pytest JUnit XML without double-counting nested suite aggregates."""
from __future__ import annotations

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _leaf_suites(root: ET.Element) -> list[ET.Element]:
    tag = _local(root.tag)
    if tag not in {"testsuite", "testsuites"}:
        raise ValueError(f"unsupported_junit_root:{tag}")

    leaves = []
    def walk(node: ET.Element):
        suites = [child for child in list(node) if _local(child.tag) == "testsuite"]
        cases = [child for child in list(node) if _local(child.tag) == "testcase"]
        if suites and cases:
            raise ValueError("ambiguous_suite_contains_both_nested_suites_and_testcases")
        if suites:
            for child in suites:
                walk(child)
        elif _local(node.tag) == "testsuite":
            leaves.append(node)

    if tag == "testsuite":
        walk(root)
    else:
        direct_cases = [child for child in list(root) if _local(child.tag) == "testcase"]
        direct_suites = [child for child in list(root) if _local(child.tag) == "testsuite"]
        if direct_cases:
            if direct_suites:
                raise ValueError("ambiguous_testsuites_root")
            raise ValueError("testcases_not_nested_in_testsuite")
        for suite in direct_suites:
            walk(suite)
    if not leaves:
        raise ValueError("junit_contains_no_leaf_testsuites")
    return leaves


def parse_junit(path: Path, exit_code: int) -> dict:
    result = {
        "junit_path": str(path),
        "pytest_exit_code": exit_code,
        "tests": 0,
        "failures": 0,
        "errors": 0,
        "skipped": 0,
        "executed": 0,
        "verdict": "BLOCKED",
        "detail": None,
    }
    try:
        root = ET.parse(path).getroot()
        suites = _leaf_suites(root)
        testcases = [case for suite in suites for case in list(suite) if _local(case.tag) == "testcase"]
        result["tests"] = len(testcases)
        result["failures"] = sum(1 for case in testcases if any(_local(child.tag) == "failure" for child in list(case)))
        result["errors"] = sum(1 for case in testcases if any(_local(child.tag) == "error" for child in list(case)))
        result["skipped"] = sum(1 for case in testcases if any(_local(child.tag) == "skipped" for child in list(case)))
        for suite in suites:
            declared = {
                "tests": int(suite.attrib.get("tests", len([c for c in list(suite) if _local(c.tag) == "testcase"]))),
                "failures": int(suite.attrib.get("failures", 0)),
                "errors": int(suite.attrib.get("errors", 0)),
                "skipped": int(suite.attrib.get("skipped", 0)),
            }
            actual_cases = [case for case in list(suite) if _local(case.tag) == "testcase"]
            actual = {
                "tests": len(actual_cases),
                "failures": sum(1 for case in actual_cases if any(_local(child.tag) == "failure" for child in list(case))),
                "errors": sum(1 for case in actual_cases if any(_local(child.tag) == "error" for child in list(case))),
                "skipped": sum(1 for case in actual_cases if any(_local(child.tag) == "skipped" for child in list(case))),
            }
            if declared != actual:
                raise ValueError(f"junit_suite_totals_mismatch declared={declared} actual={actual}")
    except (OSError, ET.ParseError, ValueError, TypeError) as exc:
        result["detail"] = f"{type(exc).__name__}: {exc}"
        return result

    result["executed"] = result["tests"] - result["skipped"]
    if result["tests"] <= 0:
        result["detail"] = "junit_reports_zero_tests"
    elif result["executed"] <= 0:
        result["detail"] = "junit_reports_no_executed_tests"
    elif result["failures"] or result["errors"]:
        result["verdict"] = "TEST_FAILED"
    elif exit_code != 0:
        result["detail"] = "pytest_nonzero_exit_without_reported_test_failures"
    else:
        result["verdict"] = "TEST_VERIFIED_CANDIDATE"
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--junit", required=True, type=Path)
    parser.add_argument("--exit-code", required=True, type=int)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = parse_junit(args.junit, args.exit_code)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["verdict"] == "TEST_VERIFIED_CANDIDATE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
