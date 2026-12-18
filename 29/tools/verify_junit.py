"""Validate pytest JUnit XML without double-counting nested suite aggregates."""
from __future__ import annotations

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Iterable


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


DEFAULT_REQUIRED_HARDENING_TESTS: tuple[str, ...] = (
    "test_preflight_rejects_symlinked_evidence_root",
    "test_git_boundary_verifier_returns_blocked_for_symlinked_preflight",
    "test_manifest_rejects_symlinked_root",
    "test_manifest_rejects_symlinked_logs_directory",
    "test_verifier_rejects_symlinked_run_root",
    "test_verifier_blocks_run_outside_authorization_validity_window",
)


def _required_test_statuses(path: Path, required_tests: Iterable[str]) -> dict:
    root = ET.parse(path).getroot()
    cases = [case for suite in _leaf_suites(root)
             for case in list(suite) if _local(case.tag) == "testcase"]
    records = []
    for case in cases:
        name = (case.attrib.get("name") or "").strip()
        classname = (case.attrib.get("classname") or "").strip()
        fqname = f"{classname}.{name}" if classname else name
        children = [_local(child.tag) for child in list(case)]
        status = "FAILED" if "failure" in children or "error" in children else (
            "SKIPPED" if "skipped" in children else "PASSED"
        )
        records.append((name, fqname, status))
    missing, non_passed = [], []
    for required in required_tests:
        matches = [status for name, fqname, status in records
                   if name == required or fqname.endswith("." + required)]
        if not matches:
            missing.append(required)
        elif any(status != "PASSED" for status in matches) or not matches:
            non_passed.append({"test": required, "statuses": matches})
    return {
        "required_count": len(tuple(required_tests)),
        "matched_cases_total": len(records),
        "missing_required_tests": missing,
        "non_passed_required_tests": non_passed,
        "required_tests_ok": not missing and not non_passed,
    }


def parse_junit(path: Path, exit_code: int, required_tests: Iterable[str] = DEFAULT_REQUIRED_HARDENING_TESTS) -> dict:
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
    required_result = _required_test_statuses(path, tuple(required_tests))
    result.update(required_result)
    if result["tests"] <= 0:
        result["detail"] = "junit_reports_zero_tests"
    elif result["executed"] <= 0:
        result["detail"] = "junit_reports_no_executed_tests"
    elif result["failures"] or result["errors"]:
        result["verdict"] = "TEST_FAILED"
    elif not result["required_tests_ok"]:
        result["detail"] = "required_hardening_tests_missing_skipped_or_failed"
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
    parser.add_argument("--required-test", action="append", dest="required_tests")
    parser.add_argument("--no-required-hardening-tests", action="store_true")
    args = parser.parse_args()
    required = () if args.no_required_hardening_tests else (tuple(args.required_tests) if args.required_tests else DEFAULT_REQUIRED_HARDENING_TESTS)
    result = parse_junit(args.junit, args.exit_code, required)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["verdict"] == "TEST_VERIFIED_CANDIDATE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
