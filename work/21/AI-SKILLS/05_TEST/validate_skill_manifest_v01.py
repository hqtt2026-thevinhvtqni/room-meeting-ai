"""Work 21 Skill Manifest v0.1 validator and semantic guardrails.

Schema validation uses jsonschema (Draft 2020-12) when installed; the
structural mirror and the semantic rules below are standard-library only.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError:  # pragma: no cover - exercised via dependency-missing path
    Draft202012Validator = None
    FormatChecker = None

SCHEMA_PATH = Path(__file__).parents[1] / "03_ARCHITECTURE" / "SKILL_MANIFEST_V0.1.schema.json"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

SEMVER = re.compile(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$")
SKILL_ID = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$")
TOOL_SCHEME = re.compile(r"^(mcp|tool|skill)://")

_REQUIRED_TOP = [
    "schema_version",
    "skill_id",
    "name",
    "version",
    "description",
    "authority",
    "inputs",
    "outputs",
    "preconditions",
    "tools",
    "procedure",
    "verification",
    "failure_handling",
    "portability",
]


def _is_object(value: Any) -> bool:
    return isinstance(value, dict)


def _is_list(value: Any) -> bool:
    return isinstance(value, list)


def _structural_errors(manifest: Any) -> list[str]:
    """Standard-library mirror of the required shape of the schema."""
    errors: list[str] = []
    if not _is_object(manifest):
        return ["manifest_must_be_object"]
    for key in _REQUIRED_TOP:
        if key not in manifest:
            errors.append("missing_required:" + key)
    if "schema_version" in manifest and manifest["schema_version"] != "0.1.0":
        errors.append("unsupported_schema_version")
    if "skill_id" in manifest and not (isinstance(manifest["skill_id"], str) and SKILL_ID.match(manifest["skill_id"])):
        errors.append("invalid_skill_id")
    if "version" in manifest and not (isinstance(manifest["version"], str) and SEMVER.match(manifest["version"])):
        errors.append("invalid_semver")
    for key in ("inputs", "outputs", "preconditions", "tools", "procedure", "failure_handling", "portability"):
        if key in manifest and not _is_list(manifest[key]):
            errors.append("must_be_array:" + key)
    if "portability" in manifest and _is_object(manifest["portability"]):
        targets = manifest["portability"].get("targets")
        if not _is_list(targets) or not targets:
            errors.append("portability_targets_required")
        else:
            if any(not isinstance(item, str) or not item for item in targets):
                errors.append("invalid_portability_target")
            valid_targets = [item for item in targets if isinstance(item, str)]
            if len(valid_targets) != len(set(valid_targets)):
                errors.append("duplicate_portability_target")
    if "verification" in manifest and _is_object(manifest["verification"]):
        checks = manifest["verification"].get("checks")
        if not _is_list(checks) or not checks:
            errors.append("verification_checks_required")
    if "procedure" in manifest and _is_list(manifest["procedure"]) and not manifest["procedure"]:
        errors.append("procedure_required")
    if "failure_handling" in manifest and _is_list(manifest["failure_handling"]) and not manifest["failure_handling"]:
        errors.append("failure_handling_required")
    if "outputs" in manifest and _is_list(manifest["outputs"]) and not manifest["outputs"]:
        errors.append("outputs_required")
    return errors


def _semantic_errors(manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    authority = manifest.get("authority")
    if not _is_object(authority) or authority.get("grants_execution") is not False:
        errors.append("skill_manifest_must_not_grant_execution")

    steps_value = manifest.get("procedure", [])
    steps = steps_value if _is_list(steps_value) else []
    numbers = [
        step.get("step") for step in steps
        if _is_object(step) and isinstance(step.get("step"), int)
        and not isinstance(step.get("step"), bool)
    ]
    if numbers and numbers != list(range(1, len(numbers) + 1)):
        errors.append("procedure_steps_must_be_sequential_from_1")

    tools_value = manifest.get("tools", [])
    tools = tools_value if _is_list(tools_value) else []
    declared = {
        item.get("ref") for item in tools
        if _is_object(item) and isinstance(item.get("ref"), str)
    }
    for step in steps:
        if not _is_object(step):
            continue
        uses_value = step.get("uses", [])
        uses = uses_value if _is_list(uses_value) else []
        for ref in uses:
            if isinstance(ref, str) and ref not in declared:
                errors.append("undeclared_tool_use:" + ref)

    verification = manifest.get("verification", {})
    checks_value = verification.get("checks", []) if _is_object(verification) else []
    checks = checks_value if _is_list(checks_value) else []
    check_ids = [
        item.get("check_id") for item in checks
        if _is_object(item) and isinstance(item.get("check_id"), str)
    ]
    if len(check_ids) != len(set(check_ids)):
        errors.append("duplicate_check_id")
    return errors


def validate_manifest(manifest: Any) -> list[str]:
    """Return a list of error codes; empty list means valid."""
    errors: list[str] = []
    if Draft202012Validator is None:
        # The structural mirror is intentionally not treated as equivalent to
        # full Draft 2020-12 validation. Never report a manifest as valid when
        # the authoritative schema engine is unavailable.
        errors.append("dependency_missing:jsonschema")
        errors.extend(_structural_errors(manifest))
    else:
        errors.extend(f"schema:{e.message}" for e in Draft202012Validator(SCHEMA, format_checker=FormatChecker()).iter_errors(manifest))
    if _is_object(manifest):
        errors.extend(_semantic_errors(manifest))
    return errors


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: validate_skill_manifest_v01.py <manifest.json>")
        return 2
    path = Path(argv[1])
    if not path.is_file():
        print("manifest_file_missing")
        return 1
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"invalid_json:{exc.msg}")
        return 1
    errors = validate_manifest(manifest)
    if errors:
        for error in errors:
            print(error)
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
