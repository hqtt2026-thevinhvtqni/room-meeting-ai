"""Static source contract checks for V2 store chunk adapter; not executed."""
from pathlib import Path
import ast

SOURCE = Path(__file__).parents[1] / "04_CODE" / "sandbox_upload_handle_chunk_lifecycle_v2_store_candidate.py"


def test_v2_chunk_adapter_uses_dict_chunk_rows_and_store_cursor():
    source = SOURCE.read_text(encoding="utf-8")
    tree = ast.parse(source)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
              and n.name == "write_chunk_locked_v2")
    calls = []
    for node in ast.walk(fn):
        if isinstance(node, ast.Call):
            name = node.func.attr if isinstance(node.func, ast.Attribute) else ""
            calls.append(name)
    assert "get_chunk" in calls
    assert "accept_chunk" in calls
    assert 'old["byte_offset"]' in source
    assert 'old["sha256"]' in source
    assert '"next_index": chunk_index + 1' in source


def test_replay_is_verified_against_stored_bytes():
    source = SOURCE.read_text(encoding="utf-8")
    assert "REPLAY_IDENTICAL" in source
    assert "hashlib.sha256(existing).hexdigest() != old_digest" in source


def test_chunk_path_has_no_pathname_open():
    source = SOURCE.read_text(encoding="utf-8")
    assert "open(" not in source
    assert "os.open(" not in source

def test_chunk_requires_immutable_core_authority_context_under_upload_lock():
    source = SOURCE.read_text(encoding="utf-8")
    assert '"row", "authority_context"' in source
    assert 'VerifiedUploadAuthorityContext.from_core_result' in source
    assert 'current_row = ledger.get(upload_id)' in source
    assert 'if current_row != row:' in source
    assert 'authority.assert_matches_ledger_row(current_row)' in source
    assert 'authority_context=authority' in source
