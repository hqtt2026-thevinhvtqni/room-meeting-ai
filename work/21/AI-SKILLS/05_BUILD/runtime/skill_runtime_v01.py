"""Work 21 Skill Runtime v0.1 — load skill packages, bind tools, execute offline.

Standard-library only. A loaded skill never gains authority: the runtime
executes the packaged procedure with explicitly bound tools and enforces the
manifest's permissions and verification rules. Lifecycle records produced here
are drafts; they never promote, rollback, or write a registry.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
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
    rollout_record: dict[str, Any] | None = None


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


def bind_file_tools(root: Path, manifest: dict[str, Any]) -> dict[str, Callable[..., Any]]:
    """Bind logical tool refs to root-scoped file operations.

    The binding is explicit and root-scoped: absolute paths, parent traversal
    and resolved paths outside `root` are rejected, mirroring the evidence
    reference rules of the Work 21 integrity verifier.
    """
    root = Path(root).resolve()
    permissions = manifest.get("permissions", {})
    scope = permissions.get("filesystem_scope", "none")
    if scope not in ("read", "read-write"):
        raise SkillRuntimeError("filesystem_access_not_granted")

    def resolve(path_text: str) -> Path:
        if not isinstance(path_text, str) or not path_text:
            raise SkillRuntimeError("invalid_path")
        candidate = Path(path_text)
        if candidate.is_absolute() or ".." in candidate.parts:
            raise SkillRuntimeError("path_escape_rejected")
        resolved = (root / candidate).resolve()
        try:
            resolved.relative_to(root)
        except ValueError as exc:
            raise SkillRuntimeError("path_escape_rejected") from exc
        return resolved

    def sandbox_read(path: str) -> str:
        target = resolve(path)
        if not target.is_file():
            raise SkillRuntimeError("file_missing")
        return target.read_text(encoding="utf-8")

    tools: dict[str, Callable[..., Any]] = {"tool://sandbox_read": sandbox_read}

    if scope == "read-write":
        def sandbox_append(path: str, content: str) -> int:
            target = resolve(path)
            data = content.encode("utf-8")
            with target.open("ab") as stream:
                stream.write(data)
            return len(data)

        tools["tool://sandbox_append"] = sandbox_append
    return tools


def format_journal_entry(entry: dict[str, Any]) -> str:
    heading = entry.get("heading")
    if not isinstance(heading, str) or not heading.startswith("## "):
        raise SkillRuntimeError("entry_heading_invalid")
    lines = [heading]
    for key in ("work", "actor", "time", "source", "read", "decide", "build", "verify", "boundaries", "status", "next"):
        label = {
            "work": "Work", "actor": "Người thực hiện", "time": "Thời gian",
            "source": "Nguồn yêu cầu", "read": "READ", "decide": "DECIDE",
            "build": "BUILD", "verify": "VERIFY", "boundaries": "Boundaries",
            "status": "Status", "next": "Next",
        }[key]
        value = entry.get(key)
        if value in (None, ""):
            continue
        lines.append(f"- {label}: {value}")
    return "\n".join(lines) + "\n"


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


def execute_work_record_filing(
    package: SkillPackage,
    *,
    work_id: str,
    entry: dict[str, Any],
    journal_path: str,
    tools: dict[str, Callable[..., Any]],
    task_id: str,
) -> ExecutionOutcome:
    """Execute the packaged 3-step procedure: READ baseline, APPEND, READ-BACK."""
    if package.skill_id != "work-record-filing":
        raise SkillRuntimeError("skill_not_supported_by_executor")
    if not work_id:
        raise SkillRuntimeError("work_id_missing")
    status = entry.get("status")
    if status not in STATUS_VOCABULARY:
        raise SkillRuntimeError("entry_status_invalid")
    verify = str(entry.get("verify", "")).strip()
    if status == "PASS" and not verify:
        raise SkillRuntimeError("pass_without_evidence")

    read = tools.get("tool://sandbox_read")
    append = tools.get("tool://sandbox_append")
    if read is None or append is None:
        raise SkillRuntimeError("required_tool_unbound")

    errors: list[str] = []
    evidence_refs = ["evidence://journal-readback"]
    try:
        before = read(journal_path)
    except SkillRuntimeError as exc:
        return ExecutionOutcome(
            status="BLOCKED", skill_id=package.skill_id, skill_version=package.version,
            work_id=work_id, errors=[exc.code],
            evidence_refs=["evidence://canonical-journal-missing"],
            rollout_record=draft_rollout_record(
                package=package, work_id=work_id, task_id=task_id,
                outcome="FAILURE", failure_codes=[exc.code],
                evidence_refs=["evidence://canonical-journal-missing"],
            ),
        )

    block = format_journal_entry(entry)
    if before and not before.endswith("\n"):
        append(journal_path, "\n")
        before = before + "\n"
    append(journal_path, block)
    expected = before + block

    after = read(journal_path)
    if after != expected:
        errors.append("readback_mismatch")
        return ExecutionOutcome(
            status="MISMATCH", skill_id=package.skill_id, skill_version=package.version,
            work_id=work_id, errors=errors, evidence_refs=evidence_refs,
            rollout_record=draft_rollout_record(
                package=package, work_id=work_id, task_id=task_id,
                outcome="FAILURE", failure_codes=errors, evidence_refs=evidence_refs,
            ),
        )
    return ExecutionOutcome(
        status="DONE", skill_id=package.skill_id, skill_version=package.version,
        work_id=work_id, errors=[], evidence_refs=evidence_refs,
        journal_entry_ref=journal_path,
        rollout_record=draft_rollout_record(
            package=package, work_id=work_id, task_id=task_id,
            outcome="SUCCESS", failure_codes=[], evidence_refs=evidence_refs,
        ),
    )
