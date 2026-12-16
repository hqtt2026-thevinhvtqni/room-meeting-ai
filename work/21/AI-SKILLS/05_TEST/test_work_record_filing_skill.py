"""Work 21 skill package integrity tests for work-record-filing.

Checks the packaged skill is internally consistent: manifest validates against
the v0.1 contract, SKILL.md frontmatter matches the manifest, and referenced
package files exist. Standard library only; jsonschema is used when installed.
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from validate_skill_manifest_v01 import validate_manifest

SKILL_DIR = Path(__file__).parents[1] / "05_BUILD" / "skills" / "work-record-filing"
MANIFEST_PATH = SKILL_DIR / "skill-manifest.json"
SKILL_MD_PATH = SKILL_DIR / "SKILL.md"
TEMPLATE_PATH = SKILL_DIR / "references" / "journal-entry-template.md"
OPENAI_YAML_PATH = SKILL_DIR / "agents" / "openai.yaml"


def parse_frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        raise AssertionError("SKILL.md has no YAML frontmatter block")
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ": " in line:
            key, value = line.split(": ", 1)
            fields[key.strip()] = value.strip()
    return fields


class WorkRecordFilingPackageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        self.skill_md = SKILL_MD_PATH.read_text(encoding="utf-8")

    def test_package_files_exist(self) -> None:
        for path in (MANIFEST_PATH, SKILL_MD_PATH, TEMPLATE_PATH, OPENAI_YAML_PATH):
            self.assertTrue(path.is_file(), f"missing package file: {path.name}")
            self.assertTrue(path.stat().st_size > 0, f"empty package file: {path.name}")

    def test_manifest_validates_against_v01(self) -> None:
        self.assertEqual(validate_manifest(self.manifest), [])

    def test_skill_md_frontmatter_matches_manifest(self) -> None:
        front = parse_frontmatter(self.skill_md)
        self.assertEqual(front.get("name"), self.manifest["skill_id"])
        self.assertTrue(front.get("description"))
        self.assertLessEqual(len(front["description"]), 1024)
        self.assertLessEqual(len(front["name"]), 64)

    def test_skill_md_covers_required_sections(self) -> None:
        for heading in ("## When to use", "## Preconditions", "## Procedure",
                        "## Failure handling", "## Verification checks", "## Boundaries"):
            self.assertIn(heading, self.skill_md, f"SKILL.md missing section: {heading}")

    def test_procedure_steps_appear_in_skill_md(self) -> None:
        for step in self.manifest["procedure"]:
            self.assertIn(str(step["step"]) + ".", self.skill_md)
            prefix = " ".join(step["action"].split()[:6])
            self.assertIn(prefix, self.skill_md, f"SKILL.md does not cover step {step['step']}")

    def test_verification_checks_appear_in_skill_md(self) -> None:
        for check in self.manifest["verification"]["checks"]:
            self.assertIn(check["check_id"], self.skill_md)

    def test_declared_tool_refs_match_skill_md(self) -> None:
        for tool in self.manifest["tools"]:
            self.assertIn(tool["ref"], self.skill_md, f"SKILL.md does not mention tool {tool['ref']}")

    def test_template_documents_status_vocabulary(self) -> None:
        template = TEMPLATE_PATH.read_text(encoding="utf-8")
        for status in ("DONE", "PASS", "BLOCKED", "DECISION", "CHƯA XÁC MINH"):
            self.assertIn(status, template)

    def test_no_execution_authority_in_package(self) -> None:
        self.assertFalse(self.manifest["authority"]["grants_execution"])
        self.assertIn("grants no runtime, registry, or lifecycle authority", self.skill_md)


if __name__ == "__main__":
    unittest.main()
