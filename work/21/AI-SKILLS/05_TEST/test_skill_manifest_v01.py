"""Work 21 Skill Manifest v0.1 unit tests (offline, evidence fixtures only)."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

try:
    from jsonschema import Draft202012Validator
    HAVE_JSONSCHEMA = True
except ImportError:
    Draft202012Validator = None
    HAVE_JSONSCHEMA = False

from validate_skill_manifest_v01 import SCHEMA, SCHEMA_PATH, validate_manifest

ARCH = Path(__file__).parents[1] / "03_ARCHITECTURE"
EXAMPLE_PATH = ARCH / "SKILL_MANIFEST_EXAMPLE_V0.1.json"


def load_example() -> dict:
    return json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))


class SkillManifestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = load_example()

    def test_bundled_example_is_valid(self) -> None:
        self.assertEqual(validate_manifest(self.manifest), [])

    @unittest.skipUnless(HAVE_JSONSCHEMA, "jsonschema not installed")
    def test_schema_definition(self) -> None:
        Draft202012Validator.check_schema(SCHEMA)

    def test_rejects_execution_authority(self) -> None:
        manifest = copy.deepcopy(self.manifest)
        manifest["authority"]["grants_execution"] = True
        self.assertIn("skill_manifest_must_not_grant_execution", validate_manifest(manifest))

    @unittest.skipUnless(HAVE_JSONSCHEMA, "jsonschema not installed")
    def test_schema_rejects_execution_authority(self) -> None:
        manifest = copy.deepcopy(self.manifest)
        manifest["authority"]["grants_execution"] = True
        self.assertTrue(list(
            Draft202012Validator(SCHEMA).iter_errors(manifest)
        ))

    def test_rejects_bad_semver(self) -> None:
        manifest = copy.deepcopy(self.manifest)
        manifest["version"] = "v1"
        self.assertTrue(any(e.startswith("schema:") or e == "invalid_semver" for e in validate_manifest(manifest)))

    def test_rejects_bad_skill_id(self) -> None:
        manifest = copy.deepcopy(self.manifest)
        manifest["skill_id"] = "Work_Record"
        self.assertTrue(any("invalid_skill_id" in e or e.startswith("schema:") for e in validate_manifest(manifest)))

    def test_rejects_non_sequential_steps(self) -> None:
        manifest = copy.deepcopy(self.manifest)
        manifest["procedure"][2]["step"] = 4
        self.assertIn("procedure_steps_must_be_sequential_from_1", validate_manifest(manifest))

    def test_rejects_undeclared_tool_use(self) -> None:
        manifest = copy.deepcopy(self.manifest)
        manifest["procedure"][1]["uses"] = ["tool://not_declared"]
        self.assertIn("undeclared_tool_use:tool://not_declared", validate_manifest(manifest))

    def test_rejects_duplicate_check_id(self) -> None:
        manifest = copy.deepcopy(self.manifest)
        manifest["verification"]["checks"].append(manifest["verification"]["checks"][0])
        self.assertIn("duplicate_check_id", validate_manifest(manifest))

    def test_rejects_empty_verification_checks(self) -> None:
        manifest = copy.deepcopy(self.manifest)
        manifest["verification"]["checks"] = []
        self.assertTrue(any("verification_checks_required" in e or e.startswith("schema:") for e in validate_manifest(manifest)))

    def test_rejects_empty_failure_handling(self) -> None:
        manifest = copy.deepcopy(self.manifest)
        manifest["failure_handling"] = []
        self.assertTrue(any("failure_handling_required" in e or e.startswith("schema:") for e in validate_manifest(manifest)))

    def test_rejects_empty_portability_targets(self) -> None:
        manifest = copy.deepcopy(self.manifest)
        manifest["portability"]["targets"] = []
        self.assertTrue(any("portability_targets_required" in e or e.startswith("schema:") for e in validate_manifest(manifest)))

    def test_rejects_unknown_top_level_property(self) -> None:
        manifest = copy.deepcopy(self.manifest)
        manifest["authority_token"] = "forbidden"
        self.assertTrue(validate_manifest(manifest))

    def test_structural_mirror_matches_schema_rejections_without_jsonschema(self) -> None:
        from validate_skill_manifest_v01 import _structural_errors
        manifest = copy.deepcopy(self.manifest)
        del manifest["procedure"]
        manifest["schema_version"] = "9.9.9"
        codes = _structural_errors(manifest)
        self.assertIn("missing_required:procedure", codes)
        self.assertIn("unsupported_schema_version", codes)

    def test_validator_fails_closed_without_jsonschema(self) -> None:
        from unittest.mock import patch
        with patch("validate_skill_manifest_v01.Draft202012Validator", None):
            errors = validate_manifest(copy.deepcopy(self.manifest))
        self.assertIn("dependency_missing:jsonschema", errors)

    def test_malformed_nested_types_return_errors_not_exceptions(self) -> None:
        malformed_cases = [
            {"tools": 7},
            {"procedure": [{"step": 1, "action": "x", "uses": 7}]},
            {"verification": {"checks": 7}},
            {"portability": {"targets": [{"unhashable": "object"}]}},
        ]
        for patch in malformed_cases:
            with self.subTest(patch=patch):
                manifest = copy.deepcopy(self.manifest)
                manifest.update(patch)
                errors = validate_manifest(manifest)
                self.assertTrue(errors)

    def test_validator_cli_passes_example(self) -> None:
        from validate_skill_manifest_v01 import main
        self.assertEqual(main(["validate_skill_manifest_v01.py", str(EXAMPLE_PATH)]), 0)


if __name__ == "__main__":
    unittest.main()
