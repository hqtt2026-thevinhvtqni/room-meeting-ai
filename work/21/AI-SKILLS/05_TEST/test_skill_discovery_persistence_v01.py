"""Work 21 Skill Discovery & Record Persistence v0.1 tests (offline)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

RUNTIME_DIR = Path(__file__).parents[1] / "05_BUILD" / "runtime"
if str(RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(RUNTIME_DIR))

from skill_discovery_persistence_v01 import (  # noqa: E402
    discover_skills,
    load_rollout_records,
    save_rollout_record,
    validate_rollout_records,
)
from skill_runtime_v01 import (  # noqa: E402
    SkillRuntimeError,
    bind_file_tools,
    draft_rollout_record,
    execute_work_record_filing,
    load_skill_package,
)

REPO_ROOT = Path(__file__).parents[4]
SKILLS_ROOT = REPO_ROOT / "work" / "21" / "AI-SKILLS" / "05_BUILD" / "skills"
PACKAGE_DIR = SKILLS_ROOT / "work-record-filing"


class DiscoverSkillsTests(unittest.TestCase):
    def test_discovers_bundled_skill(self) -> None:
        packages, errors = discover_skills(SKILLS_ROOT)
        self.assertEqual(errors, [])
        self.assertEqual([p.skill_id for p in packages], ["work-record-filing"])

    def test_broken_package_reported_not_fatal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "good").mkdir()
            for name in ("skill-manifest.json", "SKILL.md"):
                (root / "good" / name).write_bytes((PACKAGE_DIR / name).read_bytes())
            (root / "bad").mkdir()
            (root / "bad" / "skill-manifest.json").write_text("{ not json", encoding="utf-8")
            (root / "incomplete").mkdir()
            packages, errors = discover_skills(root)
            self.assertEqual([p.skill_id for p in packages], ["work-record-filing"])
            self.assertEqual([e["skill_dir"] for e in errors], ["bad"])

    def test_symlinked_package_escape_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            root = Path(tmp) / "skills"
            root.mkdir()
            external = Path(outside) / "external-skill"
            external.mkdir()
            for name in ("skill-manifest.json", "SKILL.md"):
                (external / name).write_bytes((PACKAGE_DIR / name).read_bytes())
            try:
                (root / "escaped").symlink_to(external, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("directory symlinks unavailable")
            packages, errors = discover_skills(root)
            self.assertEqual(packages, [])
            self.assertTrue(any(e["code"] == "skill_package_symlink_rejected" for e in errors))

    def test_missing_root_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SkillRuntimeError) as ctx:
                discover_skills(Path(tmp) / "nope")
            self.assertEqual(ctx.exception.code, "skills_root_missing")

    def test_duplicate_skill_id_rejects_every_conflicting_package(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for package_name in ("copy-a", "copy-b"):
                package_dir = root / package_name
                package_dir.mkdir()
                for name in ("skill-manifest.json", "SKILL.md"):
                    (package_dir / name).write_bytes((PACKAGE_DIR / name).read_bytes())
            packages, errors = discover_skills(root)
            self.assertEqual(packages, [])
            self.assertEqual(errors, [
                {"skill_dir": "copy-a", "code": "duplicate_skill_id"},
                {"skill_dir": "copy-b", "code": "duplicate_skill_id"},
            ])

    def test_no_duplicate_skill_ids_across_packages(self) -> None:
        packages, _ = discover_skills(SKILLS_ROOT)
        ids = [p.skill_id for p in packages]
        self.assertEqual(len(ids), len(set(ids)))


class RolloutRecordPersistenceTests(unittest.TestCase):
    def make_record(self, record_id: str = "rec-rollout-task-1") -> dict:
        package = load_skill_package(PACKAGE_DIR)
        return draft_rollout_record(
            package=package, work_id="21", task_id="task-1",
            outcome="SUCCESS", failure_codes=[], evidence_refs=["evidence://x"],
        ) | {"record_id": record_id}

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.records_dir = Path(self.tmp.name) / "records"
        self.records_dir.mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_save_load_roundtrip(self) -> None:
        record = self.make_record()
        path = save_rollout_record(record, self.records_dir)
        self.assertTrue(path.is_file())
        self.assertEqual(load_rollout_records(self.records_dir), [record])

    def test_overwrite_refused(self) -> None:
        save_rollout_record(self.make_record(), self.records_dir)
        with self.assertRaises(SkillRuntimeError) as ctx:
            save_rollout_record(self.make_record(), self.records_dir)
        self.assertEqual(ctx.exception.code, "record_exists")
        self.assertEqual(len(load_rollout_records(self.records_dir)), 1)

    def test_symlink_record_target_is_rejected(self) -> None:
        outside = Path(self.tmp.name) / "outside.json"
        outside.write_text("{}", encoding="utf-8")
        link = self.records_dir / "rec-rollout-task-1.json"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("file symlinks unavailable")
        with self.assertRaises(SkillRuntimeError) as ctx:
            save_rollout_record(self.make_record(), self.records_dir)
        self.assertIn(ctx.exception.code, {"record_exists", "record_create_failed"})
        self.assertEqual(outside.read_text(encoding="utf-8"), "{}")
        with self.assertRaises(SkillRuntimeError) as load_ctx:
            load_rollout_records(self.records_dir)
        self.assertEqual(load_ctx.exception.code, "record_symlink_rejected")

    def test_record_filename_must_match_embedded_record_id(self) -> None:
        record = self.make_record("rec-rollout-embedded")
        (self.records_dir / "rec-different-name.json").write_text(
            json.dumps(record), encoding="utf-8"
        )
        with self.assertRaises(SkillRuntimeError) as ctx:
            load_rollout_records(self.records_dir)
        self.assertEqual(ctx.exception.code, "record_filename_mismatch")

    def test_loaded_record_id_must_match_record_id_pattern(self) -> None:
        record = self.make_record()
        record["record_id"] = "../outside"
        (self.records_dir / "rec-malformed.json").write_text(
            json.dumps(record), encoding="utf-8"
        )
        with self.assertRaises(SkillRuntimeError) as ctx:
            load_rollout_records(self.records_dir)
        self.assertEqual(ctx.exception.code, "invalid_record_id")

    def test_non_object_json_record_fails_closed(self) -> None:
        (self.records_dir / "rec-malformed.json").write_text("[1, 2, 3]", encoding="utf-8")
        with self.assertRaises(SkillRuntimeError) as ctx:
            load_rollout_records(self.records_dir)
        self.assertEqual(ctx.exception.code, "record_shape_invalid")

    def test_non_rollout_rejected(self) -> None:
        with self.assertRaises(SkillRuntimeError) as ctx:
            save_rollout_record({"record_type": "gate_decision"}, self.records_dir)
        self.assertEqual(ctx.exception.code, "not_a_rollout_record")

    def test_bad_record_id_rejected(self) -> None:
        with self.assertRaises(SkillRuntimeError) as ctx:
            save_rollout_record(self.make_record("../evil"), self.records_dir)
        self.assertEqual(ctx.exception.code, "invalid_record_id")

    def test_validation_reports_schema_and_rejects_filename_id_alias(self) -> None:
        save_rollout_record(self.make_record(), self.records_dir)
        tampered = self.make_record("rec-rollout-task-2")
        tampered["outcome"] = "MAYBE"
        save_rollout_record(tampered, self.records_dir)
        report = validate_rollout_records(self.records_dir)
        self.assertEqual(report["rec-rollout-task-1"], [])
        self.assertTrue(any(e.startswith("schema:") for e in report["rec-rollout-task-2"]))

        # A second file cannot legally alias an existing record_id: the
        # loader must reject the filename/embedded-ID mismatch before any
        # duplicate can be admitted into the append-only record store.
        duplicate = self.make_record()
        duplicate["record_id"] = "rec-rollout-task-1"
        (self.records_dir / "rec-rollout-task-3.json").write_text(
            json.dumps(duplicate), encoding="utf-8"
        )
        with self.assertRaises(SkillRuntimeError) as ctx:
            validate_rollout_records(self.records_dir)
        self.assertEqual(ctx.exception.code, "record_filename_mismatch")


class RuntimeToPersistenceIntegrationTests(unittest.TestCase):
    """End-to-end: execute skill → persist rollout draft → validate v0.2 contract."""

    def test_executed_rollout_record_passes_contract_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            records_dir = root / "records"
            records_dir.mkdir()
            package = load_skill_package(PACKAGE_DIR)
            tools = bind_file_tools(root, package.manifest)
            (root / "journal.md").write_text("", encoding="utf-8")
            outcome = execute_work_record_filing(
                package, work_id="21",
                entry={
                    "heading": "## W21-20261215-E2E",
                    "work": "21 — AI-SKILLS",
                    "actor": "Vibe (AI agent)",
                    "build": "e2e fixture",
                    "verify": "python -m unittest → OK",
                    "evidence_refs": ["evidence://test-fixture/e2e"],
                    "status": "DONE",
                },
                journal_path="journal.md", tools=tools, task_id="task-e2e",
                run_id="run-e2e", agent_id="agent-e2e", root=root,
            )
            self.assertEqual(outcome.status, "DONE")
            save_rollout_record(outcome.rollout_record, records_dir)
            report = validate_rollout_records(records_dir)
            self.assertEqual(report["rec-rollout-task-e2e"], [])
            self.assertEqual(len(load_rollout_records(records_dir)), 1)


if __name__ == "__main__":
    unittest.main()
