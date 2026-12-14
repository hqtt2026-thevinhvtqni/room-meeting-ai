"""Static contract checks for handle-only Ledger V2 abort/recovery adapter."""
from pathlib import Path

SRC = Path(__file__).parents[1] / "04_CODE" / "sandbox_upload_handle_abort_recovery_v2_store_candidate.py"
TEXT = SRC.read_text(encoding="utf-8")


def test_abort_uses_stable_lock_and_fresh_core_authorization():
    assert "PosixWorkHandle.lock_upload" in TEXT
    assert 'authorize_abort(row, "abort") is not True' in TEXT


def test_abort_persists_intent_before_identity_checked_unlink():
    assert TEXT.index("transition_abort_intent_v2") < TEXT.index("work.unlink_regular(src, sl, identity)")


def test_abort_terminal_uses_v2_dedicated_transaction():
    assert "persist_abort_terminal_v2" in TEXT
    assert "ledger.transition(" not in TEXT
    assert "ledger.db(" not in TEXT


def test_recovery_requires_operation_scoped_core_authorization():
    assert 'operation="recover_abort"' in TEXT
    assert 'operation="recover_finalize"' in TEXT


def test_finalize_recovery_checks_inode_digest_size_and_uses_v2_completion():
    assert "source_identity != final_identity" in TEXT
    assert "digest != expected_sha or size != expected_bytes" in TEXT
    assert 'outcome="RECOVERED"' in TEXT
    assert "ledger.complete_upload(" in TEXT
    assert "ledger.record_published_identity(" in TEXT
    assert "unrecorded destination lacks same-inode staging anchor" in TEXT
    assert "work.parent(dp, create=False)" in TEXT


def test_no_pathlib_or_legacy_path_authority():
    assert "pathlib" not in TEXT
    assert "os.path." not in TEXT
