from __future__ import annotations

import os

import pytest

from execution_host.snapshot_materializer import (
    SnapshotMaterializationError,
    materialize_unsealed_snapshot,
)
from execution_host.source_digest import workspace_source_sha256


def _workspace(root):
    root.mkdir()
    (root / "src").mkdir()
    (root / "src" / "main.py").write_text("print('room-hop')\n", encoding="utf-8")
    (root / "README.md").write_text("candidate source\n", encoding="utf-8")
    return root


def test_materializes_digest_bound_copy_without_claiming_seal(tmp_path):
    source = _workspace(tmp_path / "source")
    staging = tmp_path / "staging"
    staging.mkdir()
    destination = staging / "snapshot"
    expected = workspace_source_sha256(source)

    actual = materialize_unsealed_snapshot(
        source, destination, expected_sha256=expected
    )

    assert actual == expected
    assert workspace_source_sha256(destination) == expected
    assert (destination / "src" / "main.py").read_text(encoding="utf-8") == "print('room-hop')\n"


def test_rejects_digest_mismatch_before_creating_snapshot(tmp_path):
    source = _workspace(tmp_path / "source")
    staging = tmp_path / "staging"
    staging.mkdir()
    destination = staging / "snapshot"

    with pytest.raises(SnapshotMaterializationError, match="snapshot_source_digest_mismatch"):
        materialize_unsealed_snapshot(source, destination, expected_sha256="0" * 64)

    assert not destination.exists()


def test_rejects_destination_inside_source(tmp_path):
    source = _workspace(tmp_path / "source")
    expected = workspace_source_sha256(source)

    with pytest.raises(SnapshotMaterializationError, match="snapshot_staging_must_be_separate"):
        materialize_unsealed_snapshot(
            source, source / "snapshot", expected_sha256=expected
        )


def test_rejects_hard_linked_source_file_and_cleans_partial_snapshot(tmp_path):
    source = _workspace(tmp_path / "source")
    os.link(source / "README.md", source / "README-copy.md")
    expected = workspace_source_sha256(source)
    staging = tmp_path / "staging"
    staging.mkdir()
    destination = staging / "snapshot"

    with pytest.raises(SnapshotMaterializationError, match="snapshot_hard_link_source_rejected"):
        materialize_unsealed_snapshot(source, destination, expected_sha256=expected)

    assert not destination.exists()


def test_rejects_symlink_source_root(tmp_path):
    source = _workspace(tmp_path / "source")
    alias = tmp_path / "source-alias"
    try:
        alias.symlink_to(source, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable on this runner")
    staging = tmp_path / "staging"
    staging.mkdir()
    expected = workspace_source_sha256(source)

    with pytest.raises(SnapshotMaterializationError, match="snapshot_link_or_non_directory"):
        materialize_unsealed_snapshot(alias, staging / "snapshot", expected_sha256=expected)
