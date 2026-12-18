import hashlib
import json
from pathlib import Path

import pytest
import sys

TOOLS = Path(__file__).resolve().parents[1] / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
from build_stable_manifest import build_manifest


def test_manifest_is_stable_excludes_itself_and_uses_explicit_run_id(tmp_path):
    root = tmp_path / "run-001"
    (root / "input").mkdir(parents=True)
    (root / "logs").mkdir()
    (root / "input" / "asset.ppm").write_bytes(b"ppm bytes")
    (root / "logs" / "processes.jsonl").write_text('{"status":"COMPLETED"}\n', encoding="utf-8")

    result = build_manifest(root, "run-001", "a" * 40)

    assert result["stable"] is True
    assert result["stability"] == "STABLE"
    assert result["run_id"] == "run-001"
    assert result["head_sha"] == "a" * 40
    names = {item["path"] for item in result["files"]}
    assert "logs/manifest.json" not in names
    assert "logs/manifest.sha256" not in names
    assert all(item["run_id"] == "run-001" for item in result["files"])
    manifest = root / "logs" / "manifest.json"
    recorded_hash = (root / "logs" / "manifest.sha256").read_text().split()[0]
    assert hashlib.sha256(manifest.read_bytes()).hexdigest() == recorded_hash
    assert json.loads(manifest.read_text())["files"] == result["files"]


def test_manifest_rejects_symlinks(tmp_path):
    root = tmp_path / "run-002"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("outside", encoding="utf-8")
    link = root / "outside-link.txt"
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable")
    with pytest.raises(RuntimeError, match="symlink_not_allowed"):
        build_manifest(root, "run-002", "b" * 40)


@pytest.mark.parametrize("run_id,head_sha", [("../bad", "a" * 40), ("ok", "x" * 40)])
def test_manifest_rejects_invalid_identity(tmp_path, run_id, head_sha):
    root = tmp_path / ("run" if run_id == "../bad" else "ok")
    root.mkdir()
    with pytest.raises(ValueError):
        build_manifest(root, run_id, head_sha)



def test_manifest_rejects_symlinked_root(tmp_path):
    actual = tmp_path / "actual-run"
    actual.mkdir()
    alias = tmp_path / "run-003"
    try:
        alias.symlink_to(actual, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlink creation is unavailable")
    with pytest.raises(RuntimeError, match="symlink_detected:evidence_root"):
        build_manifest(alias, "run-003", "c" * 40)


def test_manifest_rejects_symlinked_logs_directory(tmp_path):
    root = tmp_path / "run-004"
    root.mkdir()
    outside = tmp_path / "outside-logs"
    outside.mkdir()
    try:
        (root / "logs").symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlink creation is unavailable")
    with pytest.raises(RuntimeError, match="symlink_detected:manifest_logs"):
        build_manifest(root, "run-004", "d" * 40)


def test_manifest_rejects_dangling_symlink_at_temp_artifact_path(tmp_path):
    root = tmp_path / "run-005"
    (root / "logs").mkdir(parents=True)
    dangling = root / "logs" / "manifest.json.tmp"
    try:
        dangling.symlink_to(tmp_path / "does-not-exist")
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable")
    with pytest.raises(FileExistsError):
        build_manifest(root, "run-005", "e" * 40)
