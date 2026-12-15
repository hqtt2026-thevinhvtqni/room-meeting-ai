"""Static contract tests for the isolated Ledger V2 lifecycle bridge."""
from pathlib import Path

SOURCE = Path(__file__).parents[1] / "04_CODE" / "sandbox_upload_ledger_v2_lifecycle_bridge_candidate.py"
TEXT = SOURCE.read_text(encoding="utf-8")


def test_finalize_bridge_uses_only_v2_nonterminal_and_terminal_apis():
    assert 'ledger.transition_nonterminal(' in TEXT
    assert 'ledger.record_published_identity(' in TEXT
    assert 'persist_published_identity=persist_published_identity' in TEXT
    assert 'ledger.complete_upload(' in TEXT
    assert 'ledger.transition(' not in TEXT


def test_finalize_requires_fresh_core_authorization_and_complete_chunks():
    assert 'VerifiedUploadAuthorityContext.from_core_result(authorize(row, "finalize"))' in TEXT
    assert 'def fresh_for(operation, expected_state):' in TEXT
    assert 'authority_context=context' in TEXT
    assert 'row.get("received_bytes") != expected_bytes' in TEXT
    assert 'row.get("next_index") != row.get("chunk_count")' in TEXT


def test_finalize_binds_retained_handle_location_and_inode():
    for field in ("staging_parent", "staging_leaf", "destination_parent",
                  "destination_leaf", "staging_device", "staging_inode",
                  "sandbox_work_id"):
        assert field in TEXT


def test_abort_terminal_uses_dedicated_store_transaction():
    assert 'ledger.abort_upload(upload_id, outcome, authority_context=authority)' in TEXT
    assert 'def _fresh_authority(' in TEXT
    assert 'ledger.transition_nonterminal(' in TEXT


def test_recovery_is_operation_scoped_and_state_scoped():
    assert '("recover_abort", "recover_finalize")' in TEXT
    assert 'VerifiedUploadAuthorityContext.from_core_result(authorize(row, operation))' in TEXT
    assert 'return _fresh_authority(ledger, upload_id, authorize, operation, expected_state)' in TEXT
    assert 'row.get("state") != expected_state' in TEXT


def test_work_root_parent_is_normalized_without_dot_component():
    assert 'parent not in ("", ".")' in TEXT
    assert 'return f"{parent}/{leaf}" if parent not in ("", ".") else leaf' in TEXT
