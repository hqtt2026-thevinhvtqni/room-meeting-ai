"""Work 21 Skill Runtime v0.1 tests — offline, temp workspaces only."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

RUNTIME_DIR = Path(__file__).parents[1] / "05_BUILD" / "runtime"
if str(RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(RUNTIME_DIR))

from skill_runtime_v01 import (  # noqa: E402
    ExecutionOutcome,
    SkillPackage,
    SkillRuntimeError,
    bind_file_tools,
    draft_rollout_record,
    execute_work_record_filing,
    format_journal_entry,
    load_skill_package,
)

REPO_ROOT = Path(__file__).parents[4]
PACKAGE_DIR = REPO_ROOT / "work" / "21" / "AI-SKILLS" / "05_BUILD" / "skills" / "work-record-filing"


def sample_entry() -> dict[str, str]:
    return {
        "heading": "## W21-20261215-RUNTIME-TEST",
        "work": "21 — AI-SKILLS",
        "actor": "Vibe (AI agent)",
        "time": "2026-12-15T09:30:00+07:00",
        "read": "work/21 README",
        "build": "test fixture",
        "verify": "python -m unittest → 9/9 OK",
        "status": "DONE",
        "next": "QE review",
    }


class LoadSkillPackageTests(unittest.TestCase):
    def test_loads_bundled_package(self) -> None:
        package = load_skill_package(PACKAGE_DIR)
        self.assertIsInstance(package, SkillPackage)
        self.assertEqual(package.skill_id, "work-record-filing")
        self.assertEqual(package.frontmatter["name"], "work-record-filing")
        self.assertTrue(package.skill_md_sha256.startswith("sha256:"))

    def test_rejects_missing_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SkillRuntimeError) as ctx:
                load_skill_package(Path(tmp))
            self.assertEqual(ctx.exception.code, "manifest_missing")

    def test_rejects_invalid_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "skill-manifest.json").write_text(json.dumps({"schema_version": "0.1.0"}), encoding="utf-8")
            (Path(tmp) / "SKILL.md").write_text("---\nname: x\ndescription: y\n---\nbody\n", encoding="utf-8")
            with self.assertRaises(SkillRuntimeError) as ctx:
                load_skill_package(Path(tmp))
            self.assertEqual(ctx.exception.code, "manifest_invalid")

    def test_rejects_frontmatter_name_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            manifest = json.loads((PACKAGE_DIR / "skill-manifest.json").read_text(encoding="utf-8"))
            (Path(tmp) / "skill-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            (Path(tmp) / "SKILL.md").write_text("---\nname: wrong\ndescription: x\n---\n", encoding="utf-8")
            with self.assertRaises(SkillRuntimeError) as ctx:
                load_skill_package(Path(tmp))
            self.assertEqual(ctx.exception.code, "frontmatter_name_mismatch")


class BindFileToolsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "journal.md").write_text("base\n", encoding="utf-8")
        self.manifest = json.loads((PACKAGE_DIR / "skill-manifest.json").read_text(encoding="utf-8"))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_read_within_root(self) -> None:
        tools = bind_file_tools(self.root, self.manifest)
        self.assertEqual(tools["tool://sandbox_read"]("journal.md"), "base\n")

    def test_append_within_root(self) -> None:
        tools = bind_file_tools(self.root, self.manifest)
        written = tools["tool://sandbox_append"]("journal.md", "more\n")
        self.assertEqual(written, 5)
        self.assertEqual((self.root / "journal.md").read_text(encoding="utf-8"), "base\nmore\n")

    def test_rejects_absolute_path(self) -> None:
        tools = bind_file_tools(self.root, self.manifest)
        with self.assertRaises(SkillRuntimeError) as ctx:
            tools["tool://sandbox_read"]("/etc/passwd")
        self.assertEqual(ctx.exception.code, "path_escape_rejected")

    def test_rejects_parent_traversal(self) -> None:
        tools = bind_file_tools(self.root, self.manifest)
        with self.assertRaises(SkillRuntimeError) as ctx:
            tools["tool://sandbox_append"]("../outside.txt", "x")
        self.assertEqual(ctx.exception.code, "path_escape_rejected")

    def test_rejects_missing_file(self) -> None:
        tools = bind_file_tools(self.root, self.manifest)
        with self.assertRaises(SkillRuntimeError) as ctx:
            tools["tool://sandbox_read"]("missing.md")
        self.assertEqual(ctx.exception.code, "file_missing")

    def test_read_only_scope_has_no_append(self) -> None:
        manifest = json.loads((PACKAGE_DIR / "skill-manifest.json").read_text(encoding="utf-8"))
        manifest["permissions"]["filesystem_scope"] = "read"
        tools = bind_file_tools(self.root, manifest)
        self.assertNotIn("tool://sandbox_append", tools)
        with self.assertRaises(SkillRuntimeError) as ctx:
            bind_file_tools(self.root, {**manifest, "permissions": {"filesystem_scope": "none"}})
        self.assertEqual(ctx.exception.code, "filesystem_access_not_granted")


class FormatJournalEntryTests(unittest.TestCase):
    def test_formats_template_fields(self) -> None:
        block = format_journal_entry(sample_entry())
        self.assertTrue(block.startswith("## W21-20261215-RUNTIME-TEST\n"))
        self.assertIn("- Status: DONE", block)
        self.assertIn("- VERIFY: python -m unittest → 9/9 OK", block)
        self.assertTrue(block.endswith("\n"))

    def test_rejects_bad_heading(self) -> None:
        entry = sample_entry()
        entry["heading"] = "W21 no hash"
        with self.assertRaises(SkillRuntimeError) as ctx:
            format_journal_entry(entry)
        self.assertEqual(ctx.exception.code, "entry_heading_invalid")


class ExecuteWorkRecordFilingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.package = load_skill_package(PACKAGE_DIR)
        self.tools = bind_file_tools(self.root, self.package.manifest)
        self.journal = "journal.md"
        (self.root / self.journal).write_text("", encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_happy_path_done_with_readback(self) -> None:
        outcome = execute_work_record_filing(
            self.package, work_id="21", entry=sample_entry(),
            journal_path=self.journal, tools=self.tools, task_id="task-1",
        )
        self.assertIsInstance(outcome, ExecutionOutcome)
        self.assertEqual(outcome.status, "DONE")
        self.assertEqual(outcome.errors, [])
        self.assertEqual(outcome.journal_entry_ref, self.journal)
        self.assertIn("- Status: DONE", (self.root / self.journal).read_text(encoding="utf-8"))

    def test_missing_journal_blocked(self) -> None:
        outcome = execute_work_record_filing(
            self.package, work_id="21", entry=sample_entry(),
            journal_path="missing.md", tools=self.tools, task_id="task-1",
        )
        self.assertEqual(outcome.status, "BLOCKED")
        self.assertEqual(outcome.errors, ["file_missing"])
        self.assertEqual(outcome.rollout_record["outcome"], "FAILURE")
        self.assertEqual(outcome.rollout_record["failure_codes"], ["file_missing"])

    def test_mismatch_detected_on_tampered_file(self) -> None:
        class TamperingAppend:
            def __call__(self, path: str, content: str) -> int:
                return self.tools["tool://sandbox_append"](path, content + "TAMPERED")

        tampering = TamperingAppend()
        tampering.tools = self.tools
        tools = dict(self.tools)
        tools["tool://sandbox_append"] = tampering
        outcome = execute_work_record_filing(
            self.package, work_id="21", entry=sample_entry(),
            journal_path=self.journal, tools=tools, task_id="task-1",
        )
        self.assertEqual(outcome.status, "MISMATCH")
        self.assertIn("readback_mismatch", outcome.errors)
        self.assertEqual(outcome.rollout_record["outcome"], "FAILURE")

    def test_pass_without_evidence_rejected(self) -> None:
        entry = sample_entry()
        entry["status"] = "PASS"
        entry["verify"] = ""
        with self.assertRaises(SkillRuntimeError) as ctx:
            execute_work_record_filing(
                self.package, work_id="21", entry=entry,
                journal_path=self.journal, tools=self.tools, task_id="task-1",
            )
        self.assertEqual(ctx.exception.code, "pass_without_evidence")

    def test_invalid_status_rejected(self) -> None:
        entry = sample_entry()
        entry["status"] = "OK"
        with self.assertRaises(SkillRuntimeError) as ctx:
            execute_work_record_filing(
                self.package, work_id="21", entry=entry,
                journal_path=self.journal, tools=self.tools, task_id="task-1",
            )
        self.assertEqual(ctx.exception.code, "entry_status_invalid")

    def test_unknown_skill_rejected(self) -> None:
        package = load_skill_package(PACKAGE_DIR)
        manifest = dict(package.manifest)
        manifest["skill_id"] = "other-skill"
        forged = SkillPackage(
            package_dir=package.package_dir, manifest=manifest,
            skill_md=package.skill_md, frontmatter=package.frontmatter,
            skill_md_sha256=package.skill_md_sha256,
        )
        with self.assertRaises(SkillRuntimeError) as ctx:
            execute_work_record_filing(
                forged, work_id="21", entry=sample_entry(),
                journal_path=self.journal, tools=self.tools, task_id="task-1",
            )
        self.assertEqual(ctx.exception.code, "skill_not_supported_by_executor")

    def test_rollout_record_shape(self) -> None:
        outcome = execute_work_record_filing(
            self.package, work_id="21", entry=sample_entry(),
            journal_path=self.journal, tools=self.tools, task_id="task-9",
        )
        record = outcome.rollout_record
        self.assertEqual(record["record_type"], "rollout")
        self.assertEqual(record["schema_version"], "0.2.0")
        self.assertEqual(record["work_id"], "21")
        self.assertEqual(record["skill_id"], "work-record-filing")
        self.assertEqual(record["outcome"], "SUCCESS")
        self.assertEqual(record["redaction"], {"secrets_removed": True, "sensitive_data_removed": True})
        self.assertTrue(record["source_digest"].startswith("sha256:"))


class DraftRolloutRecordTests(unittest.TestCase):
    def test_draft_never_claims_execution_authority(self) -> None:
        package = load_skill_package(PACKAGE_DIR)
        record = draft_rollout_record(
            package=package, work_id="21", task_id="task-x",
            outcome="SUCCESS", failure_codes=[], evidence_refs=["evidence://x"],
        )
        self.assertNotIn("authority", record)
        self.assertFalse(record["redaction"]["secrets_removed"] is False)


if __name__ == "__main__":
    unittest.main()
