"""Work 21 Skill Runtime v0.1 tests — offline, temp workspaces only.

WP-21-CONTRACT-05 criteria: single-agent write, concurrent multi-agent writes,
crash mid-write, path traversal and symlink, retry/duplicate writes, journal
verification after every write.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any

RUNTIME_DIR = Path(__file__).parents[1] / "05_BUILD" / "runtime"
if str(RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(RUNTIME_DIR))

import skill_runtime_v01 as runtime  # noqa: E402
from skill_runtime_v01 import (  # noqa: E402
    ExecutionOutcome,
    JournalFileLock,
    SkillPackage,
    SkillRuntimeError,
    bind_file_tools,
    draft_rollout_record,
    execute_work_record_filing,
    format_journal_entry,
    load_skill_package,
    verify_journal,
)

REPO_ROOT = Path(__file__).parents[4]
PACKAGE_DIR = REPO_ROOT / "work" / "21" / "AI-SKILLS" / "05_BUILD" / "skills" / "work-record-filing"


def sample_entry(status: str = "DONE", verify_text: str = "python -m unittest → 20/20 OK", evidence_refs: list[str] | None = None) -> dict[str, Any]:
    return {
        "heading": "## W21-20261215-RUNTIME-TEST",
        "work": "21 — AI-SKILLS",
        "actor": "Vibe (AI agent)",
        "time": "2026-12-15T09:30:00+07:00",
        "read": "work/21 README",
        "build": "test fixture",
        "verify": verify_text,
        "evidence_refs": evidence_refs if evidence_refs is not None else ["evidence://test-fixture/runtime-tests"],
        "status": status,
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

    def test_rejects_symlink_escape(self) -> None:
        with tempfile.TemporaryDirectory() as outside:
            outside_path = Path(outside)
            (outside_path / "secret.txt").write_text("top secret", encoding="utf-8")
            link_dir = self.root / "sub"
            link_dir.mkdir()
            os.symlink(outside_path, link_dir / "link")
            tools = bind_file_tools(self.root, self.manifest)
            with self.assertRaises(SkillRuntimeError) as ctx:
                tools["tool://sandbox_read"]("sub/link/secret.txt")
            self.assertEqual(ctx.exception.code, "path_escape_rejected")
            with self.assertRaises(SkillRuntimeError) as ctx:
                tools["tool://sandbox_append"]("sub/link/secret.txt", "x")
            self.assertEqual(ctx.exception.code, "path_escape_rejected")

    def test_rejects_missing_file(self) -> None:
        tools = bind_file_tools(self.root, self.manifest)
        with self.assertRaises(SkillRuntimeError) as ctx:
            tools["tool://sandbox_read"]("missing.md")
        self.assertEqual(ctx.exception.code, "file_missing")

    def test_undeclared_tool_is_not_bound_even_when_scope_allows_it(self) -> None:
        manifest = json.loads((PACKAGE_DIR / "skill-manifest.json").read_text(encoding="utf-8"))
        manifest["tools"] = [tool for tool in manifest["tools"] if tool["ref"] != "tool://sandbox_append"]
        tools = bind_file_tools(self.root, manifest)
        self.assertIn("tool://sandbox_read", tools)
        self.assertNotIn("tool://sandbox_append", tools)

    def test_read_only_scope_has_no_append(self) -> None:
        manifest = json.loads((PACKAGE_DIR / "skill-manifest.json").read_text(encoding="utf-8"))
        manifest["permissions"]["filesystem_scope"] = "read"
        tools = bind_file_tools(self.root, manifest)
        self.assertIn("tool://sandbox_read", tools)
        self.assertNotIn("tool://sandbox_append", tools)
        with self.assertRaises(SkillRuntimeError) as ctx:
            bind_file_tools(self.root, {**manifest, "permissions": {"filesystem_scope": "none"}})
        self.assertEqual(ctx.exception.code, "filesystem_access_not_granted")


class FormatJournalEntryTests(unittest.TestCase):
    def test_formats_identity_timestamp_and_digest(self) -> None:
        block = format_journal_entry({
            **sample_entry(), "run_id": "run-1", "agent_id": "agent-1",
            "entry_time": "2026-12-15T09:30:00Z",
        })
        self.assertTrue(block.startswith("## W21-20261215-RUNTIME-TEST\n"))
        self.assertIn("- Run ID: run-1", block)
        self.assertIn("- Agent ID: agent-1", block)
        self.assertIn("- Entry Time: 2026-12-15T09:30:00Z", block)
        self.assertIn("- Status: DONE", block)
        self.assertRegex(block, r"- Entry Digest: sha256:[a-f0-9]{64}\n$")
        self.assertEqual(verify_journal(block), [])

    def test_rejects_bad_heading(self) -> None:
        entry = {**sample_entry(), "run_id": "run-1", "agent_id": "agent-1", "heading": "W21 no hash"}
        with self.assertRaises(SkillRuntimeError) as ctx:
            format_journal_entry(entry)
        self.assertEqual(ctx.exception.code, "entry_heading_invalid")

    def test_rejects_missing_identity(self) -> None:
        with self.assertRaises(SkillRuntimeError) as ctx:
            format_journal_entry(sample_entry())
        self.assertEqual(ctx.exception.code, "entry_identity_missing")

    def test_rejects_trailing_bytes_after_digest(self) -> None:
        block = format_journal_entry({**sample_entry(), "run_id": "run-1", "agent_id": "agent-1"})
        self.assertTrue(any(e == "entry_digest_not_final_line" for e in verify_journal(block + "extra\n")))

    def test_rejects_duplicate_digest_lines(self) -> None:
        block = format_journal_entry({**sample_entry(), "run_id": "run-1", "agent_id": "agent-1"})
        digest_line = next(line for line in block.splitlines() if line.startswith("- Entry Digest:"))
        self.assertTrue(any(e == "entry_digest_line_count_invalid" for e in verify_journal(block + digest_line + "\n")))

    def test_detects_tampered_entry_digest(self) -> None:
        block = format_journal_entry({**sample_entry(), "run_id": "run-1", "agent_id": "agent-1"})
        tampered = block.replace("- Status: DONE", "- Status: PASS")
        errors = verify_journal(tampered)
        self.assertTrue(any(e.startswith("entry_digest_mismatch") for e in errors))


class JournalFileLockTests(unittest.TestCase):
    def test_exclusive_acquisition(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "journal.md"
            acquired = []
            with JournalFileLock(target):
                def try_acquire() -> None:
                    try:
                        with JournalFileLock(target, timeout_seconds=0.05):
                            acquired.append(True)
                    except SkillRuntimeError as exc:
                        acquired.append(exc.code)
                thread = threading.Thread(target=try_acquire)
                thread.start()
                thread.join()
            self.assertEqual(acquired, ["locked"])

    def test_stale_lock_is_not_reclaimed_by_age(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "journal.md"
            lock_path = target.with_name(target.name + ".lock")
            lock_path.mkdir()
            (lock_path / "owner").write_text("other-owner", encoding="utf-8")
            old = os.path.getmtime(lock_path) - 120
            os.utime(lock_path, (old, old))
            with self.assertRaises(SkillRuntimeError) as ctx:
                with JournalFileLock(target, timeout_seconds=0.05, stale_seconds=0.01):
                    pass
            self.assertEqual(ctx.exception.code, "locked")
            self.assertTrue((lock_path / "owner").exists())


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

    def execute(self, entry: dict[str, str], run_id: str = "run-1", **kwargs) -> ExecutionOutcome:
        return execute_work_record_filing(
            self.package, work_id="21", entry=entry, journal_path=self.journal,
            tools=self.tools, task_id="task-1", run_id=run_id, agent_id="agent-1",
            root=self.root, **kwargs,
        )

    def test_single_agent_done_with_readback_and_journal_check(self) -> None:
        outcome = self.execute(sample_entry())
        self.assertEqual(outcome.status, "DONE")
        self.assertEqual(outcome.task_status, "DONE")
        self.assertEqual(outcome.errors, [])
        self.assertEqual(outcome.run_id, "run-1")
        text = (self.root / self.journal).read_text(encoding="utf-8")
        self.assertIn("- Status: DONE", text)
        self.assertIn('- Evidence Refs (JSON): ["evidence://test-fixture/runtime-tests"]', text)
        self.assertEqual(verify_journal(text), [])
        lock_path = (self.root / self.journal).with_name(self.journal + ".lock")
        self.assertFalse(lock_path.exists())

    def test_existing_preamble_gets_separator(self) -> None:
        (self.root / self.journal).write_text("preamble without newline", encoding="utf-8")
        outcome = self.execute(sample_entry())
        self.assertEqual(outcome.status, "DONE")
        self.assertIn("preamble without newline\n## W21-20261215-RUNTIME-TEST", (self.root / self.journal).read_text(encoding="utf-8"))

    def test_executor_invokes_bound_read_for_baseline_and_readback(self) -> None:
        original_read = self.tools["tool://sandbox_read"]
        calls: list[str] = []

        def tracking_read(path: str) -> str:
            calls.append(path)
            return original_read(path)

        tools = dict(self.tools)
        tools["tool://sandbox_read"] = tracking_read
        outcome = execute_work_record_filing(
            self.package, work_id="21", entry=sample_entry(), journal_path=self.journal,
            tools=tools, task_id="task-1", run_id="run-1", agent_id="agent-1", root=self.root,
        )
        self.assertEqual(outcome.status, "DONE")
        self.assertEqual(calls, [self.journal, self.journal])

    def test_baseline_read_failure_blocks_without_writing(self) -> None:
        tools = dict(self.tools)

        def failed_read(path: str) -> str:
            raise SkillRuntimeError("journal_read_failed")

        tools["tool://sandbox_read"] = failed_read
        outcome = execute_work_record_filing(
            self.package, work_id="21", entry=sample_entry(), journal_path=self.journal,
            tools=tools, task_id="task-1", run_id="run-1", agent_id="agent-1", root=self.root,
        )
        self.assertEqual(outcome.status, "BLOCKED")
        self.assertEqual((self.root / self.journal).read_text(encoding="utf-8"), "")

    def test_readback_failure_never_returns_done(self) -> None:
        original_read = self.tools["tool://sandbox_read"]
        calls = 0

        def fail_second_read(path: str) -> str:
            nonlocal calls
            calls += 1
            if calls == 2:
                raise SkillRuntimeError("journal_read_failed")
            return original_read(path)

        tools = dict(self.tools)
        tools["tool://sandbox_read"] = fail_second_read
        outcome = execute_work_record_filing(
            self.package, work_id="21", entry=sample_entry(), journal_path=self.journal,
            tools=tools, task_id="task-1", run_id="run-1", agent_id="agent-1", root=self.root,
        )
        self.assertEqual(outcome.status, "MISMATCH")
        self.assertIn("readback_unavailable", outcome.errors)

    def test_executor_invokes_bound_append_capability(self) -> None:
        original_append = self.tools["tool://sandbox_append"]
        calls: list[tuple[str, str]] = []

        def tracking_append(path: str, content: str) -> int:
            calls.append((path, content))
            return original_append(path, content)

        tools = dict(self.tools)
        tools["tool://sandbox_append"] = tracking_append
        outcome = execute_work_record_filing(
            self.package, work_id="21", entry=sample_entry(), journal_path=self.journal,
            tools=tools, task_id="task-1", run_id="run-1", agent_id="agent-1", root=self.root,
        )
        self.assertEqual(outcome.status, "DONE")
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], self.journal)
        self.assertIn("- Run ID: run-1", calls[0][1])

    def test_bound_append_preserves_existing_bytes_and_returns_suffix_size(self) -> None:
        target = self.root / self.journal
        target.write_bytes(b"existing\r\n")
        suffix = "## appended\n"
        written = self.tools["tool://sandbox_append"](self.journal, suffix)
        self.assertEqual(written, len(suffix.encode("utf-8")))
        self.assertEqual(target.read_bytes(), b"existing\r\n" + suffix.encode("utf-8"))
        self.assertEqual(list(self.root.glob("journal.md.tmp-*")), [])

    def test_missing_journal_blocked(self) -> None:
        (self.root / self.journal).unlink()
        outcome = self.execute(sample_entry())
        self.assertEqual(outcome.status, "BLOCKED")
        self.assertEqual(outcome.errors, ["file_missing"])
        self.assertEqual(outcome.rollout_record["outcome"], "FAILURE")
        self.assertEqual(outcome.rollout_record["failure_codes"], ["file_missing"])

    def test_lock_timeout_returns_locked(self) -> None:
        lock_path = (self.root / self.journal).with_name(self.journal + ".lock")
        lock_path.write_text("pid=other\n", encoding="utf-8")
        outcome = self.execute(sample_entry(), lock_timeout_seconds=0.05)
        self.assertEqual(outcome.status, "LOCKED")
        self.assertEqual(outcome.errors, ["locked"])
        self.assertEqual(outcome.rollout_record["outcome"], "FAILURE")

    def test_existing_lock_is_not_reclaimed_and_write_is_locked(self) -> None:
        lock_path = (self.root / self.journal).with_name(self.journal + ".lock")
        lock_path.mkdir()
        (lock_path / "owner").write_text("other-owner", encoding="utf-8")
        outcome = self.execute(sample_entry(), lock_timeout_seconds=0.05, stale_lock_seconds=0.01)
        self.assertEqual(outcome.status, "LOCKED")
        self.assertTrue((lock_path / "owner").exists())

    def test_lock_owner_initialization_failure_retains_ownerless_lock(self) -> None:
        lock_path = (self.root / self.journal).with_name(self.journal + ".lock")
        original_open = Path.open

        def fail_owner_open(path: Path, *args: object, **kwargs: object):
            if path.name == "owner" and args and args[0] == "x":
                raise OSError("simulated owner-file creation failure")
            return original_open(path, *args, **kwargs)

        Path.open = fail_owner_open  # type: ignore[assignment]
        try:
            with self.assertRaises(SkillRuntimeError) as ctx:
                with JournalFileLock(self.root / self.journal, timeout_seconds=0.01):
                    self.fail("lock acquisition must fail when owner metadata cannot be created")
        finally:
            Path.open = original_open  # type: ignore[assignment]

        self.assertEqual(ctx.exception.code, "locked")
        self.assertTrue(lock_path.is_dir())
        self.assertFalse((lock_path / "owner").exists())

    def test_lock_owner_partial_write_failure_preserves_partial_metadata(self) -> None:
        lock_path = (self.root / self.journal).with_name(self.journal + ".lock")
        original_open = Path.open

        class PartialOwnerWriter:
            def __init__(self, stream):
                self.stream = stream

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                self.stream.close()

            def write(self, value: str) -> None:
                self.stream.write("partial-owner")
                self.stream.flush()
                raise OSError("simulated owner metadata write failure")

            def flush(self) -> None:
                self.stream.flush()

        def fail_owner_write(path: Path, *args: object, **kwargs: object):
            stream = original_open(path, *args, **kwargs)
            if path.name == "owner" and args and args[0] == "x":
                return PartialOwnerWriter(stream)
            return stream

        Path.open = fail_owner_write  # type: ignore[assignment]
        try:
            with self.assertRaises(SkillRuntimeError) as ctx:
                with JournalFileLock(self.root / self.journal, timeout_seconds=0.01):
                    self.fail("lock acquisition must fail when owner metadata write fails")
        finally:
            Path.open = original_open  # type: ignore[assignment]

        self.assertEqual(ctx.exception.code, "locked")
        self.assertTrue(lock_path.is_dir())
        self.assertEqual((lock_path / "owner").read_text(encoding="utf-8"), "partial-owner")

    def test_crash_during_write_returns_failed_and_journal_untouched(self) -> None:
        original_replace = runtime.os.replace

        def crashing_replace(src: str, dst: str) -> None:
            raise OSError("simulated crash mid-write")

        runtime.os.replace = crashing_replace
        try:
            outcome = self.execute(sample_entry())
        finally:
            runtime.os.replace = original_replace
        self.assertEqual(outcome.status, "FAILED")
        self.assertIn("journal_write_failed", outcome.errors)
        self.assertEqual((self.root / self.journal).read_text(encoding="utf-8"), "")
        leftovers = list(self.root.glob("journal.md.tmp-*"))
        self.assertEqual(leftovers, [])

    def test_tampered_readback_returns_mismatch(self) -> None:
        original_read = self.tools["tool://sandbox_read"]

        def tampered_read(path: str) -> str:
            return original_read(path) + "TAMPERED"

        tools = dict(self.tools)
        tools["tool://sandbox_read"] = tampered_read
        outcome = execute_work_record_filing(
            self.package, work_id="21", entry=sample_entry(), journal_path=self.journal,
            tools=tools, task_id="task-1", run_id="run-1", agent_id="agent-1", root=self.root,
        )
        self.assertEqual(outcome.status, "MISMATCH")
        self.assertIn("readback_mismatch", outcome.errors)
        self.assertEqual(outcome.rollout_record["outcome"], "FAILURE")

    def test_pass_without_verification_summary_rejected(self) -> None:
        with self.assertRaises(SkillRuntimeError) as ctx:
            self.execute(sample_entry(status="PASS", verify_text=""))
        self.assertEqual(ctx.exception.code, "pass_without_evidence")

    def test_non_string_verification_summary_rejected(self) -> None:
        with self.assertRaises(SkillRuntimeError) as ctx:
            self.execute(sample_entry(status="PASS") | {"verify": ["not", "a", "string"]})
        self.assertEqual(ctx.exception.code, "verification_summary_invalid")

    def test_done_without_task_evidence_refs_rejected(self) -> None:
        with self.assertRaises(SkillRuntimeError) as ctx:
            self.execute(sample_entry(status="DONE", evidence_refs=[]))
        self.assertEqual(ctx.exception.code, "task_evidence_refs_missing")

    def test_pass_without_task_evidence_refs_rejected(self) -> None:
        with self.assertRaises(SkillRuntimeError) as ctx:
            self.execute(sample_entry(status="PASS", evidence_refs=[]))
        self.assertEqual(ctx.exception.code, "task_evidence_refs_missing")

    def test_malformed_task_evidence_refs_rejected(self) -> None:
        with self.assertRaises(SkillRuntimeError) as ctx:
            self.execute(sample_entry(status="DONE", evidence_refs=["evidence://valid", "  "]))
        self.assertEqual(ctx.exception.code, "evidence_refs_invalid")

    def test_runtime_done_is_separate_from_task_pass(self) -> None:
        outcome = self.execute(sample_entry(status="PASS"))
        self.assertEqual(outcome.status, "DONE")
        self.assertEqual(outcome.task_status, "PASS")
        self.assertIn("evidence://test-fixture/runtime-tests", outcome.evidence_refs)
        self.assertIn("evidence://journal-readback", outcome.evidence_refs)

    def test_multiline_heading_rejected(self) -> None:
        with self.assertRaises(SkillRuntimeError) as ctx:
            self.execute(sample_entry() | {"heading": "## valid heading\n## injected heading"})
        self.assertEqual(ctx.exception.code, "entry_heading_invalid")

    def test_multiline_entry_field_rejected(self) -> None:
        with self.assertRaises(SkillRuntimeError) as ctx:
            self.execute(sample_entry() | {"verify": "verified\n## injected heading"})
        self.assertEqual(ctx.exception.code, "entry_field_invalid")

    def test_multiline_identity_rejected(self) -> None:
        with self.assertRaises(SkillRuntimeError) as ctx:
            execute_work_record_filing(
                self.package, work_id="21", entry=sample_entry(), journal_path=self.journal,
                tools=self.tools, task_id="task-1", run_id="run-1\n- Status: PASS",
                agent_id="agent-1", root=self.root,
            )
        self.assertEqual(ctx.exception.code, "entry_identity_invalid")

    def test_invalid_status_rejected(self) -> None:
        with self.assertRaises(SkillRuntimeError) as ctx:
            self.execute(sample_entry(status="OK"))
        self.assertEqual(ctx.exception.code, "entry_status_invalid")

    def test_missing_run_id_rejected(self) -> None:
        with self.assertRaises(SkillRuntimeError) as ctx:
            execute_work_record_filing(
                self.package, work_id="21", entry=sample_entry(), journal_path=self.journal,
                tools=self.tools, task_id="task-1", run_id="", agent_id="agent-1", root=self.root,
            )
        self.assertEqual(ctx.exception.code, "entry_identity_missing")

    def test_unknown_skill_rejected(self) -> None:
        manifest = dict(self.package.manifest)
        manifest["skill_id"] = "other-skill"
        forged = SkillPackage(
            package_dir=self.package.package_dir, manifest=manifest,
            skill_md=self.package.skill_md, frontmatter=self.package.frontmatter,
            skill_md_sha256=self.package.skill_md_sha256,
        )
        with self.assertRaises(SkillRuntimeError) as ctx:
            execute_work_record_filing(
                forged, work_id="21", entry=sample_entry(), journal_path=self.journal,
                tools=self.tools, task_id="task-1", run_id="run-1", agent_id="agent-1", root=self.root,
            )
        self.assertEqual(ctx.exception.code, "skill_not_supported_by_executor")

    def test_rollout_record_shape(self) -> None:
        record = self.execute(sample_entry()).rollout_record
        self.assertEqual(record["record_type"], "rollout")
        self.assertEqual(record["schema_version"], "0.2.0")
        self.assertEqual(record["work_id"], "21")
        self.assertEqual(record["skill_id"], "work-record-filing")
        self.assertEqual(record["outcome"], "SUCCESS")
        self.assertEqual(record["redaction"], {"secrets_removed": True, "sensitive_data_removed": True})
        self.assertTrue(record["source_digest"].startswith("sha256:"))

    def test_draft_never_claims_execution_authority(self) -> None:
        record = draft_rollout_record(
            package=self.package, work_id="21", task_id="task-x",
            outcome="SUCCESS", failure_codes=[], evidence_refs=["evidence://x"],
        )
        self.assertNotIn("authority", record)
        self.assertTrue(record["redaction"]["secrets_removed"])


class IdempotencyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.package = load_skill_package(PACKAGE_DIR)
        self.tools = bind_file_tools(self.root, self.package.manifest)
        self.journal = "journal.md"
        (self.root / self.journal).write_text("", encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_retry_with_same_run_id_skips_second_write(self) -> None:
        first = execute_work_record_filing(
            self.package, work_id="21", entry=sample_entry(), journal_path=self.journal,
            tools=self.tools, task_id="task-1", run_id="run-1", agent_id="agent-1", root=self.root,
        )
        second = execute_work_record_filing(
            self.package, work_id="21", entry=sample_entry(), journal_path=self.journal,
            tools=self.tools, task_id="task-1", run_id="run-1", agent_id="agent-1", root=self.root,
        )
        self.assertEqual(first.status, "DONE")
        self.assertFalse(first.duplicate_skipped)
        self.assertEqual(second.status, "DONE")
        self.assertTrue(second.duplicate_skipped)
        text = (self.root / self.journal).read_text(encoding="utf-8")
        self.assertEqual(text.count("- Run ID: run-1"), 1)
        self.assertEqual(verify_journal(text), [])

    def test_distinct_run_ids_both_written(self) -> None:
        for run_id in ("run-1", "run-2"):
            outcome = execute_work_record_filing(
                self.package, work_id="21", entry=sample_entry(), journal_path=self.journal,
                tools=self.tools, task_id="task-1", run_id=run_id, agent_id="agent-1", root=self.root,
            )
            self.assertEqual(outcome.status, "DONE")
        text = (self.root / self.journal).read_text(encoding="utf-8")
        self.assertEqual(text.count("## W21-20261215-RUNTIME-TEST"), 2)
        self.assertEqual(verify_journal(text), [])


class ConcurrentMultiAgentTests(unittest.TestCase):
    def test_many_agents_write_without_interleaving(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = load_skill_package(PACKAGE_DIR)
            tools = bind_file_tools(root, package.manifest)
            journal = "journal.md"
            (root / journal).write_text("", encoding="utf-8")
            outcomes: dict[int, ExecutionOutcome] = {}
            errors: list[Exception] = []

            def worker(index: int) -> None:
                try:
                    outcomes[index] = execute_work_record_filing(
                        package, work_id="21",
                        entry=sample_entry(verify_text=f"worker {index} evidence"),
                        journal_path=journal, tools=tools, task_id=f"task-{index}",
                        run_id=f"run-{index}", agent_id=f"agent-{index}", root=root,
                        lock_timeout_seconds=30.0,
                    )
                except Exception as exc:  # pragma: no cover
                    errors.append(exc)

            threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()

            self.assertEqual(errors, [])
            self.assertEqual({status.status for status in outcomes.values()}, {"DONE"})
            text = (root / journal).read_text(encoding="utf-8")
            for index in range(8):
                self.assertEqual(text.count(f"- Run ID: run-{index}\n"), 1)
                self.assertIn(f"worker {index} evidence", text)
            self.assertEqual(verify_journal(text), [])


if __name__ == "__main__":
    unittest.main()
