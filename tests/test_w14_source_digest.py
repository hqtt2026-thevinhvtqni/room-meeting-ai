import pytest

from execution_host.source_digest import (
    WorkspaceDigestError,
    _validate_windows_component_name,
    workspace_source_sha256,
)


def test_digest_is_stable_and_changes_with_source_bytes(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    (root / "app.py").write_text("print('one')\n", encoding="utf-8")
    first = workspace_source_sha256(root)
    assert first == workspace_source_sha256(root)
    (root / "app.py").write_text("print('two')\n", encoding="utf-8")
    assert workspace_source_sha256(root) != first


def test_git_metadata_and_python_caches_are_excluded(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    (root / "app.py").write_text("pass\n", encoding="utf-8")
    baseline = workspace_source_sha256(root)
    (root / ".git").mkdir()
    (root / ".git" / "config").write_text("ignored", encoding="utf-8")
    (root / "__pycache__").mkdir()
    (root / "__pycache__" / "module.pyc").write_bytes(b"ignored")
    assert workspace_source_sha256(root) == baseline


def test_symlink_is_rejected_when_platform_supports_it(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("outside", encoding="utf-8")
    try:
        (root / "linked.txt").symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation unavailable on this host")
    with pytest.raises(WorkspaceDigestError, match="link_or_reparse_point"):
        workspace_source_sha256(root)


def test_non_directory_root_is_rejected(tmp_path):
    file_path = tmp_path / "not-a-directory"
    file_path.write_text("x", encoding="utf-8")
    with pytest.raises(WorkspaceDigestError, match="root_not_plain_directory"):
        workspace_source_sha256(file_path)


def test_windows_ambiguous_components_are_rejected_cross_platform():
    for name in (
        "CON.txt",
        "PRN.log",
        "CONIN$",
        "CONOUT$.log",
        "COM9.cfg",
        "LPT1.txt",
        "COM¹.txt",
        "LPT³.log",
        "trailing.",
        "trailing ",
    ):
        with pytest.raises(WorkspaceDigestError, match="windows_ambiguous_name"):
            _validate_windows_component_name(name)


def test_trailing_dot_and_space_names_are_rejected_cross_platform(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    candidate = root / "ambiguous."
    candidate.write_text("ambiguous", encoding="utf-8")
    if not any(item.name == "ambiguous." for item in root.iterdir()):
        pytest.skip("host filesystem normalizes trailing-dot names")
    with pytest.raises(WorkspaceDigestError, match="windows_ambiguous_name"):
        workspace_source_sha256(root)


def test_case_colliding_paths_are_rejected_on_case_sensitive_hosts(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    (root / "Config.json").write_text("one", encoding="utf-8")
    (root / "config.json").write_text("two", encoding="utf-8")
    if len(list(root.iterdir())) != 2:
        pytest.skip("host filesystem is case-insensitive")
    with pytest.raises(WorkspaceDigestError, match="case_or_unicode_collision"):
        workspace_source_sha256(root)


def test_unicode_normalization_collisions_are_rejected(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    (root / "caf\u00e9.txt").write_text("one", encoding="utf-8")
    (root / "cafe\u0301.txt").write_text("two", encoding="utf-8")
    with pytest.raises(WorkspaceDigestError, match="case_or_unicode_collision"):
        workspace_source_sha256(root)
