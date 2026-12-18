"""Work 21 Skill Runtime v0.1 — load skill packages, bind tools, execute offline.

WP-21-CONTRACT-05 hardening: exclusive file lock, atomic append via
write-temp-then-replace, idempotency keys (run_id), journal entries carrying
run_id / agent_id / timestamp / digest, and write failures surfaced as
MISMATCH, LOCKED or FAILED — never DONE.

Standard-library only. A loaded skill never gains authority: the runtime
executes the packaged procedure with explicitly bound tools and enforces the
manifest's permissions and verification rules. Lifecycle records produced here
are drafts; they never promote, rollback, or write a registry.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

_TEST_DIR = Path(__file__).resolve().parents[2] / "05_TEST"
if str(_TEST_DIR) not in sys.path:
    sys.path.insert(0, str(_TEST_DIR))

try:
    from validate_skill_manifest_v01 import validate_manifest
except ImportError as exc:  # pragma: no cover
    raise SystemExit("DEPENDENCY_MISSING: validate_skill_manifest_v01.py not found") from exc

FRONTMATTER = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)
STATUS_VOCABULARY = ("DONE", "PASS", "BLOCKED", "DECISION", "CHƯA XÁC MINH")
RUN_ID_LINE = re.compile(r"^- Run ID: (.+)$", re.MULTILINE)
DIGEST_LINE_PREFIX = "- Entry Digest: sha256:"

DEFAULT_LOCK_TIMEOUT_SECONDS = 15.0
DEFAULT_STALE_LOCK_SECONDS = 30.0


class SkillRuntimeError(Exception):
    def __init__(self, code: str, message: str = ""):
        super().__init__(message or code)
        self.code = code


@dataclass(frozen=True)
class SkillPackage:
    package_dir: Path
    manifest: dict[str, Any]
    skill_md: str
    frontmatter: dict[str, str]
    skill_md_sha256: str

    @property
    def skill_id(self) -> str:
        return str(self.manifest["skill_id"])

    @property
    def version(self) -> str:
        return str(self.manifest["version"])


@dataclass
class ExecutionOutcome:
    status: str
    skill_id: str
    skill_version: str
    work_id: str
    errors: list[str] = field(default_factory=list)
    evidence_refs: list[str] = field(default_factory=list)
    journal_entry_ref: str | None = None
    run_id: str | None = None
    duplicate_skipped: bool = False
    rollout_record: dict[str, Any] | None = None
    task_status: str | None = None


def load_skill_package(package_dir: Path) -> SkillPackage:
    package_dir = Path(package_dir)
    manifest_path = package_dir / "skill-manifest.json"
    skill_md_path = package_dir / "SKILL.md"
    if not manifest_path.is_file():
        raise SkillRuntimeError("manifest_missing")
    if not skill_md_path.is_file():
        raise SkillRuntimeError("skill_md_missing")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors = validate_manifest(manifest)
    if errors:
        raise SkillRuntimeError("manifest_invalid", "; ".join(errors))
    skill_md = skill_md_path.read_text(encoding="utf-8")
    match = FRONTMATTER.match(skill_md)
    if not match:
        raise SkillRuntimeError("frontmatter_missing")
    frontmatter: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ": " in line:
            key, value = line.split(": ", 1)
            frontmatter[key.strip()] = value.strip()
    if frontmatter.get("name") != manifest["skill_id"]:
        raise SkillRuntimeError("frontmatter_name_mismatch")
    if not frontmatter.get("description"):
        raise SkillRuntimeError("frontmatter_description_missing")
    return SkillPackage(
        package_dir=package_dir,
        manifest=manifest,
        skill_md=skill_md,
        frontmatter=frontmatter,
        skill_md_sha256="sha256:" + hashlib.sha256(skill_md_path.read_bytes()).hexdigest(),
    )


def resolve_scoped_path(root: Path, path_text: str) -> Path:
    """Resolve `path_text` under `root`, rejecting escapes (shared rules)."""
    if not isinstance(path_text, str) or not path_text:
        raise SkillRuntimeError("invalid_path")
    candidate = Path(path_text)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise SkillRuntimeError("path_escape_rejected")
    root = Path(root).resolve()
    resolved = (root / candidate).resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise SkillRuntimeError("path_escape_rejected") from exc
    return resolved


def bind_file_tools(root: Path, manifest: dict[str, Any]) -> dict[str, Callable[..., Any]]:
    """Bind logical tool refs to root-scoped file operations.

    The binding is explicit and root-scoped: absolute paths, parent traversal,
    symlink escapes and resolved paths outside `root` are rejected, mirroring
    the evidence reference rules of the Work 21 integrity verifier.
    """
    permissions = manifest.get("permissions", {})
    scope = permissions.get("filesystem_scope", "none")
    if scope not in ("read", "read-write"):
        raise SkillRuntimeError("filesystem_access_not_granted")
    declared_refs = {
        item.get("ref")
        for item in manifest.get("tools", [])
        if isinstance(item, dict) and isinstance(item.get("ref"), str)
    }

    def sandbox_read(path: str) -> str:
        target = resolve_scoped_path(root, path)
        if not target.is_file():
            raise SkillRuntimeError("file_missing")
        try:
            return target.read_text(encoding="utf-8")
        except OSError as exc:
            raise SkillRuntimeError("journal_read_failed") from exc

    tools: dict[str, Callable[..., Any]] = {}
    if "tool://sandbox_read" in declared_refs:
        tools["tool://sandbox_read"] = sandbox_read

    if scope == "read-write" and "tool://sandbox_append" in declared_refs:
        def sandbox_append(path: str, content: str) -> int:
            """Atomically append UTF-8 content using a same-directory temp file.

            The executor holds JournalFileLock while invoking this capability.
            The callback, not the executor, owns the physical write operation.
            """
            target = resolve_scoped_path(root, path)
            if not target.is_file():
                raise SkillRuntimeError("file_missing")
            data = content.encode("utf-8")
            temp_path = target.with_name(f"{target.name}.tmp-{uuid.uuid4().hex}")
            try:
                existing = target.read_bytes()
                with temp_path.open("xb") as stream:
                    stream.write(existing)
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temp_path, target)
            except OSError as exc:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass
                raise SkillRuntimeError("journal_write_failed") from exc
            return len(data)

        tools["tool://sandbox_append"] = sandbox_append
    return tools


class JournalFileLock:
    """Crash-conservative inter-process lock.

    Atomic directory creation provides exclusivity. Locks are never reclaimed
    by age: a slow live holder must not be evicted. A crashed holder may leave
    a stale directory and require explicit operator recovery. Release verifies
    the ownership token before removing the lock.
    """

    def __init__(self, target: Path, timeout_seconds: float = DEFAULT_LOCK_TIMEOUT_SECONDS,
                 stale_seconds: float = DEFAULT_STALE_LOCK_SECONDS,
                 poll_seconds: float = 0.02):
        self.target = Path(target)
        self.lock_path = self.target.with_name(self.target.name + ".lock")
        self.timeout_seconds = timeout_seconds
        self.poll_seconds = poll_seconds
        self._acquired = False
        self._owner_token = uuid.uuid4().hex

    def __enter__(self) -> "JournalFileLock":
        deadline = time.monotonic() + self.timeout_seconds
        while True:
            try:
                self.lock_path.mkdir()
            except FileExistsError:
                if time.monotonic() >= deadline:
                    raise SkillRuntimeError("locked")
                time.sleep(self.poll_seconds)
                continue
            try:
                owner = self.lock_path / "owner"
                with owner.open("x", encoding="utf-8") as stream:
                    stream.write(self._owner_token)
                    stream.flush()
                    os.fsync(stream.fileno())
            except OSError:
                # Do not remove a lock whose ownership cannot be established.
                raise SkillRuntimeError("locked")
            self._acquired = True
            return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if not self._acquired:
            return
        try:
            owner = self.lock_path / "owner"
            if owner.is_file() and owner.read_text(encoding="utf-8") == self._owner_token:
                owner.unlink()
                self.lock_path.rmdir()
        finally:
            self._acquired = False

def _entry_digest(block_without_digest: str) -> str:
    return "sha256:" + hashlib.sha256(block_without_digest.encode("utf-8")).hexdigest()


def format_journal_entry(entry: dict[str, Any]) -> str:
    """Render a single-line-safe journal entry with digest protection."""
    heading = entry.get("heading")
    if not isinstance(heading, str) or not heading.startswith("## ") or "\n" in heading or "\r" in heading:
        raise SkillRuntimeError("entry_heading_invalid")
    run_id = entry.get("run_id")
    agent_id = entry.get("agent_id")
    if any(value is None or (isinstance(value, str) and not value.strip())
           for value in (run_id, agent_id)):
        raise SkillRuntimeError("entry_identity_missing")
    if any(not isinstance(value, str) or "\n" in value or "\r" in value
           for value in (run_id, agent_id)):
        raise SkillRuntimeError("entry_identity_invalid")
    entry_time = entry.get("entry_time") or datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    if not isinstance(entry_time, str) or not entry_time.strip() or "\n" in entry_time or "\r" in entry_time:
        raise SkillRuntimeError("entry_time_invalid")
    lines = [heading, f"- Run ID: {run_id}", f"- Agent ID: {agent_id}", f"- Entry Time: {entry_time}"]
    for key, label in (
        ("work", "Work"), ("actor", "Người thực hiện"), ("time", "Thời gian"),
        ("source", "Nguồn yêu cầu"), ("read", "READ"), ("decide", "DECIDE"),
        ("build", "BUILD"), ("verify", "VERIFY"), ("boundaries", "Boundaries"),
        ("status", "Status"), ("next", "Next"),
    ):
        value = entry.get(key)
        if value in (None, ""):
            continue
        if not isinstance(value, str) or "\n" in value or "\r" in value:
            raise SkillRuntimeError("entry_field_invalid")
        lines.append(f"- {label}: {value}")
    evidence_refs = entry.get("evidence_refs", [])
    if not isinstance(evidence_refs, list) or any(
        not isinstance(ref, str) or not ref.strip() or "\n" in ref or "\r" in ref
        for ref in evidence_refs
    ):
        raise SkillRuntimeError("evidence_refs_invalid")
    if evidence_refs:
        lines.append("- Evidence Refs (JSON): " + json.dumps(evidence_refs, ensure_ascii=False, separators=(",", ":")))
    block = "\n".join(lines) + "\n"
    return block + f"{DIGEST_LINE_PREFIX}{_entry_digest(block)[7:]}\n"


def verify_journal(text: str) -> list[str]:
    """Check every entry block: digest validity and run_id uniqueness."""
    errors: list[str] = []
    blocks = re.split(r"^(?=## )", text, flags=re.MULTILINE)
    seen_run_ids: set[str] = set()
    for block in blocks:
        if not block.strip() or not block.startswith("## "):
            continue
        if "- Run ID: " not in block or "- Entry Digest: sha256:" not in block:
            errors.append("entry_missing_identity_or_digest")
            continue
        run_id_match = RUN_ID_LINE.search(block)
        run_id = run_id_match.group(1).strip() if run_id_match else ""
        if not run_id:
            errors.append("entry_run_id_missing")
        elif run_id in seen_run_ids:
            errors.append("duplicate_run_id:" + run_id)
        seen_run_ids.add(run_id)
        # Exactly one digest marker, and it must terminate the entry.
        if block.count(DIGEST_LINE_PREFIX) != 1:
            errors.append("entry_digest_line_count_invalid")
            continue
        body, _, digest_tail = block.rpartition(DIGEST_LINE_PREFIX)
        if not body or not digest_tail.endswith("\n") or digest_tail.count("\n") != 1:
            errors.append("entry_digest_not_final_line")
            continue
        digest_value = digest_tail[:-1]
        if not re.fullmatch(r"[0-9a-f]{64}", digest_value):
            errors.append("entry_digest_format_invalid")
            continue
        expected = _entry_digest(body.rstrip("\n") + "\n")
        recorded = "sha256:" + digest_value
        if expected != recorded:
            errors.append("entry_digest_mismatch:" + (run_id or "?"))
    return errors


def draft_rollout_record(
    *, package: SkillPackage, work_id: str, task_id: str,
    outcome: str, failure_codes: list[str], evidence_refs: list[str],
) -> dict[str, Any]:
    """Build a lifecycle-contracts v0.2 rollout record draft (never submitted)."""
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    return {
        "record_type": "rollout",
        "schema_version": "0.2.0",
        "work_id": work_id,
        "record_id": f"rec-rollout-{task_id}",
        "created_at": now,
        "source_refs": [f"file:{package.package_dir.name}/SKILL.md"],
        "task_id": task_id,
        "skill_id": package.skill_id,
        "skill_version": package.version,
        "source_digest": package.skill_md_sha256,
        "outcome": outcome,
        "failure_codes": failure_codes,
        "evidence_refs": evidence_refs,
        "redaction": {"secrets_removed": True, "sensitive_data_removed": True},
    }


def _outcome(
    status: str, package: SkillPackage, work_id: str, task_id: str,
    run_id: str, errors: list[str], evidence_refs: list[str],
    journal_entry_ref: str | None = None, duplicate_skipped: bool = False,
    task_status: str | None = None,
) -> ExecutionOutcome:
    failure_codes = list(errors) if status != "DONE" else []
    return ExecutionOutcome(
        status=status, skill_id=package.skill_id, skill_version=package.version,
        work_id=work_id, errors=list(errors), evidence_refs=evidence_refs,
        journal_entry_ref=journal_entry_ref, run_id=run_id,
        duplicate_skipped=duplicate_skipped,
        task_status=task_status,
        rollout_record=draft_rollout_record(
            package=package, work_id=work_id, task_id=task_id,
            outcome="SUCCESS" if status == "DONE" else "FAILURE",
            failure_codes=failure_codes, evidence_refs=evidence_refs,
        ),
    )


def execute_work_record_filing(
    package: SkillPackage,
    *,
    work_id: str,
    entry: dict[str, Any],
    journal_path: str,
    tools: dict[str, Callable[..., Any]],
    task_id: str,
    run_id: str,
    agent_id: str,
    root: str | Path,
    lock_timeout_seconds: float = DEFAULT_LOCK_TIMEOUT_SECONDS,
    stale_lock_seconds: float = DEFAULT_STALE_LOCK_SECONDS,
) -> ExecutionOutcome:
    """Execute journal persistence; task status and runtime status stay separate.

    Runtime DONE means append + exact read-back + journal-integrity verification.
    The caller's task status is returned separately and is never inferred from
    the runtime result. Evidence references are declared, not dereferenced.
    """
    if package.skill_id != "work-record-filing":
        raise SkillRuntimeError("skill_not_supported_by_executor")
    if not isinstance(work_id, str) or not work_id.strip():
        raise SkillRuntimeError("work_id_missing")
    if any(value is None or (isinstance(value, str) and not value.strip())
           for value in (run_id, agent_id)):
        raise SkillRuntimeError("entry_identity_missing")
    if any(not isinstance(value, str) or "\n" in value or "\r" in value
           for value in (run_id, agent_id)):
        raise SkillRuntimeError("entry_identity_invalid")
    status = entry.get("status")
    if status not in STATUS_VOCABULARY:
        raise SkillRuntimeError("entry_status_invalid")
    verify_value = entry.get("verify", "")
    if not isinstance(verify_value, str):
        raise SkillRuntimeError("verification_summary_invalid")
    verify = verify_value.strip()
    if status == "PASS" and not verify:
        raise SkillRuntimeError("pass_without_evidence")
    raw_evidence_refs = entry.get("evidence_refs", [])
    if not isinstance(raw_evidence_refs, list) or any(
        not isinstance(ref, str) or not ref.strip() or "\n" in ref or "\r" in ref for ref in raw_evidence_refs
    ):
        raise SkillRuntimeError("evidence_refs_invalid")
    task_evidence_refs = [ref.strip() for ref in raw_evidence_refs]
    if status in ("DONE", "PASS") and not task_evidence_refs:
        raise SkillRuntimeError("task_evidence_refs_missing")

    read = tools.get("tool://sandbox_read")
    append = tools.get("tool://sandbox_append")
    if read is None or append is None:
        raise SkillRuntimeError("required_tool_unbound")

    entry = dict(entry)
    entry["evidence_refs"] = task_evidence_refs
    entry["run_id"] = run_id
    entry["agent_id"] = agent_id
    entry.setdefault("entry_time", datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"))
    block = format_journal_entry(entry)
    runtime_evidence_refs = ["evidence://journal-readback"]

    try:
        target = resolve_scoped_path(Path(root), journal_path)
        with JournalFileLock(
            target, timeout_seconds=lock_timeout_seconds,
            stale_seconds=stale_lock_seconds,
        ):
            try:
                current = read(journal_path)
            except SkillRuntimeError as exc:
                if exc.code in ("file_missing", "journal_read_failed"):
                    return _outcome("BLOCKED", package, work_id, task_id, run_id,
                                    [exc.code], ["evidence://canonical-journal-unreadable"],
                                    task_status=status)
                raise
            except OSError:
                return _outcome("BLOCKED", package, work_id, task_id, run_id,
                                ["journal_read_failed"], ["evidence://canonical-journal-unreadable"],
                                task_status=status)
            if f"- Run ID: {run_id}\n" in current:
                return _outcome("DONE", package, work_id, task_id, run_id,
                                [], task_evidence_refs + ["evidence://duplicate-run-skipped"],
                                journal_entry_ref=journal_path, duplicate_skipped=True,
                                task_status=status)

            separator = "" if (not current or current.endswith("\n")) else "\n"
            suffix = separator + block
            updated = current + suffix
            try:
                append(journal_path, suffix)
            except SkillRuntimeError as exc:
                if exc.code != "journal_write_failed":
                    raise
                return _outcome("FAILED", package, work_id, task_id, run_id,
                                ["journal_write_failed"], ["evidence://journal-write-failure"],
                                task_status=status)
            except OSError:
                return _outcome("FAILED", package, work_id, task_id, run_id,
                                ["journal_write_failed"], ["evidence://journal-write-failure"],
                                task_status=status)

            try:
                after = read(journal_path)
            except (SkillRuntimeError, OSError):
                return _outcome("MISMATCH", package, work_id, task_id, run_id,
                                ["readback_unavailable"], task_evidence_refs + ["evidence://journal-readback-failed"],
                                task_status=status)
            if after != updated:
                return _outcome("MISMATCH", package, work_id, task_id, run_id,
                                ["readback_mismatch"], task_evidence_refs + runtime_evidence_refs,
                                task_status=status)
            journal_errors = verify_journal(after)
            if journal_errors:
                return _outcome("MISMATCH", package, work_id, task_id, run_id,
                                journal_errors, task_evidence_refs + runtime_evidence_refs,
                                task_status=status)
            return _outcome("DONE", package, work_id, task_id, run_id, [],
                            task_evidence_refs + runtime_evidence_refs,
                            journal_entry_ref=journal_path, task_status=status)
    except SkillRuntimeError as exc:
        if exc.code == "locked":
            return _outcome("LOCKED", package, work_id, task_id, run_id,
                            ["locked"], ["evidence://journal-lock-timeout"],
                            task_status=status)
        raise
