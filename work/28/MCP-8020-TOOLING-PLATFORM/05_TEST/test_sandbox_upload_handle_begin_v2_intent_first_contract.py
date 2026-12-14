"""Static source contract checks for intent-first BEGIN candidate; not executed."""
from pathlib import Path
import ast

SOURCE = Path(__file__).parents[1] / "04_CODE" / "sandbox_upload_handle_begin_v2_intent_first_candidate.py"


def _source():
    return SOURCE.read_text(encoding="utf-8")


def test_durable_intent_reservation_precedes_filesystem_creation():
    tree = ast.parse(_source())
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
              and n.name == "begin_handle_upload_intent_first")
    calls = []
    for node in ast.walk(fn):
        if isinstance(node, ast.Call):
            name = node.func.attr if isinstance(node.func, ast.Attribute) else (
                node.func.id if isinstance(node.func, ast.Name) else ""
            )
            calls.append((name, node.lineno))
    reserve_line = min(line for name, line in calls if name == "reserve_begin_intent")
    create_line = min(line for name, line in calls if name == "create_exclusive")
    commit_line = min(line for name, line in calls if name == "commit_begin_intent")
    assert reserve_line < create_line < commit_line


def test_no_legacy_ledger_begin_api_or_pathname_file_access():
    source = _source()
    assert "ledger.begin(" not in source
    assert "open(" not in source
    assert "os.open(" not in source
    assert "Path(" not in source


def test_prepared_intent_retry_requires_recovery():
    source = _source()
    assert 'PREPARED begin intent requires authorized recovery' in source
    assert "get_intent_by_key" in source


def test_ambiguous_commit_uses_fresh_ledger_readback_before_cleanup():
    source = _source()
    assert "ambiguous SQLite commit" in source
    assert "ledger.by_key(" in source
    assert "work.unlink_regular(staging_fd, staging_leaf, created_identity)" in source
    assert "work.flush_directory(staging_fd)" in source

def test_prepared_intent_persists_staging_locator_and_identity_before_session_commit():
    source = _source()
    assert '"upload_id": upload_id' in source
    assert '"staging_parent": staging_parent' in source
    assert '"staging_leaf": staging_leaf' in source
    assert 'ledger.record_begin_staging_identity(' in source
    assert source.index('ledger.record_begin_staging_identity(') < source.index('ledger.commit_begin_intent(')
