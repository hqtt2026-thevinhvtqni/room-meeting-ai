"""Work 21 Skill Discovery & Record Persistence v0.1.

Offline companion to the skill runtime (WP-21-CONTRACT-06):

- ``discover_skills``: index packaged skills under a skills root without
  executing anything; invalid packages are reported, never loaded partially.
- ``save_rollout_record`` / ``load_rollout_records``: persist runtime draft
  rollout records as one JSON file per record (no overwrite, no registry).
- ``validate_rollout_records``: bridge persisted drafts to the lifecycle
  contracts v0.2 schema (jsonschema when installed) plus cross-record
  duplicate ``record_id`` checks.

Standard-library only; ``jsonschema`` is required for contract validation.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

_RUNTIME_DIR = Path(__file__).resolve().parent
if str(_RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(_RUNTIME_DIR))

try:
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover
    Draft202012Validator = None

from skill_runtime_v01 import SkillPackage, SkillRuntimeError, load_skill_package  # noqa: E402

_CONTRACTS_SCHEMA_PATH = _RUNTIME_DIR.parents[1] / "03_ARCHITECTURE" / "SKILL_LIFECYCLE_DATA_CONTRACTS_V0.2.schema.json"
RECORD_ID = re.compile(r"^rec-[a-z0-9][a-z0-9._-]*$")


def discover_skills(skills_root: Path) -> tuple[list[SkillPackage], list[dict[str, str]]]:
    """Index every ``<dir>/skill-manifest.json`` + ``<dir>/SKILL.md`` package.

    Returns valid packages and per-directory error entries; a broken package
    never aborts discovery of the others.
    """
    skills_root = Path(skills_root)
    if not skills_root.is_dir():
        raise SkillRuntimeError("skills_root_missing")
    skills_root = skills_root.resolve(strict=True)
    candidates: list[tuple[str, SkillPackage]] = []
    errors: list[dict[str, str]] = []
    for manifest_path in sorted(skills_root.glob("*/skill-manifest.json")):
        package_dir = manifest_path.parent
        try:
            if package_dir.is_symlink():
                raise SkillRuntimeError("skill_package_symlink_rejected")
            resolved_package = package_dir.resolve(strict=True)
            resolved_package.relative_to(skills_root)
            for filename in ("skill-manifest.json", "SKILL.md"):
                candidate = package_dir / filename
                if candidate.is_symlink():
                    raise SkillRuntimeError("skill_file_symlink_rejected")
                candidate.resolve(strict=True).relative_to(skills_root)
            candidates.append((package_dir.name, load_skill_package(resolved_package)))
        except SkillRuntimeError as exc:
            errors.append({"skill_dir": package_dir.name, "code": exc.code})
        except ValueError:
            errors.append({"skill_dir": package_dir.name, "code": "skill_path_escape_rejected"})
        except (json.JSONDecodeError, OSError) as exc:
            errors.append({"skill_dir": package_dir.name, "code": f"unreadable:{exc}"})

    # Reject every package in an identity collision; never select by path order.
    by_skill_id: dict[str, list[str]] = {}
    for package_name, package in candidates:
        by_skill_id.setdefault(package.skill_id, []).append(package_name)
    duplicate_ids = {skill_id for skill_id, names in by_skill_id.items() if len(names) > 1}
    packages: list[SkillPackage] = []
    for package_name, package in candidates:
        if package.skill_id in duplicate_ids:
            errors.append({"skill_dir": package_name, "code": "duplicate_skill_id"})
        else:
            packages.append(package)
    errors.sort(key=lambda item: (item["skill_dir"], item["code"]))
    return packages, errors


def _records_dir(records_dir: Path) -> Path:
    records_dir = Path(records_dir)
    if not records_dir.is_dir() or records_dir.is_symlink():
        raise SkillRuntimeError("records_dir_missing_or_symlink")
    return records_dir.resolve(strict=True)


def save_rollout_record(record: dict[str, Any], records_dir: Path) -> Path:
    """Persist one draft rollout record; refuses overwrite (append-only store)."""
    records_dir = _records_dir(records_dir)
    if not isinstance(record, dict) or record.get("record_type") != "rollout":
        raise SkillRuntimeError("not_a_rollout_record")
    if record.get("schema_version") != "0.2.0":
        raise SkillRuntimeError("unsupported_record_schema_version")
    record_id = record.get("record_id", "")
    if not isinstance(record_id, str) or not RECORD_ID.match(record_id):
        raise SkillRuntimeError("invalid_record_id")
    target = records_dir / f"{record_id}.json"
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    payload = (json.dumps(record, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    try:
        fd = os.open(target, flags, 0o600)
    except FileExistsError as exc:
        raise SkillRuntimeError("record_exists") from exc
    except OSError as exc:
        raise SkillRuntimeError("record_create_failed", str(exc)) from exc
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError as exc:
        try:
            target.unlink(missing_ok=True)
        except OSError:
            pass
        raise SkillRuntimeError("record_write_failed", str(exc)) from exc
    return target


def load_rollout_records(records_dir: Path) -> list[dict[str, Any]]:
    """Load every persisted rollout record, sorted by record_id."""
    records_dir = _records_dir(records_dir)
    records: list[dict[str, Any]] = []
    for path in sorted(records_dir.glob("rec-*.json")):
        try:
            if path.is_symlink():
                raise SkillRuntimeError("record_symlink_rejected", path.name)
            path.resolve(strict=True).relative_to(records_dir)
            record = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(record, dict):
                raise SkillRuntimeError("record_shape_invalid", path.name)
            record_id = record.get("record_id")
            if not isinstance(record_id, str) or not RECORD_ID.fullmatch(record_id):
                raise SkillRuntimeError("invalid_record_id", path.name)
            if path.name != f"{record_id}.json":
                raise SkillRuntimeError("record_filename_mismatch", path.name)
            records.append(record)
        except ValueError as exc:
            raise SkillRuntimeError("record_path_escape_rejected", path.name) from exc
        except json.JSONDecodeError as exc:
            raise SkillRuntimeError("corrupt_record", f"{path.name}: {exc}") from exc
        except OSError as exc:
            raise SkillRuntimeError("record_read_failed", f"{path.name}: {exc}") from exc
    return records


def validate_rollout_records(records_dir: Path) -> dict[str, list[str]]:
    """Validate persisted records against contracts v0.2 + cross-record rules."""
    records = load_rollout_records(records_dir)
    report: dict[str, list[str]] = {}
    seen_ids: dict[str, str] = {}
    for record in records:
        record_id = str(record.get("record_id", "?"))
        errors: list[str] = []
        if record_id in seen_ids:
            errors.append(f"duplicate_record_id_with:{seen_ids[record_id]}")
        seen_ids[record_id] = record_id
        if Draft202012Validator is None:
            errors.append("jsonschema_missing")
        else:
            schema = json.loads(_CONTRACTS_SCHEMA_PATH.read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(schema)
            for issue in Draft202012Validator(schema).iter_errors(record):
                errors.append("schema:" + issue.message)
        report[record_id] = errors
    return report
