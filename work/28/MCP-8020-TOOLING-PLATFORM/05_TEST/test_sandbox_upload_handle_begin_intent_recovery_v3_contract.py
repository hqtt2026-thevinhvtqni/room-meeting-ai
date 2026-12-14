"""Static contract checks for PREPARED BEGIN intent recovery v3."""
from pathlib import Path

ROOT = Path(__file__).parents[1] / "04_CODE"
SRC = (ROOT / "sandbox_upload_handle_begin_intent_recovery_v3_candidate.py").read_text(encoding="utf-8")
BEGIN = (ROOT / "sandbox_upload_handle_begin_v2_intent_first_candidate.py").read_text(encoding="utf-8")
STORE = (ROOT / "sandbox_upload_ledger_v2_store_candidate.py").read_text(encoding="utf-8")


def test_recovery_uses_same_idempotency_lock_as_begin():
    assert 'lock_name = "begin:" + hashlib.sha256(' in SRC
    assert 'PosixWorkHandle.lock_upload(lock_directory_fd, lock_name)' in SRC
    assert 'lock_name = "begin:" + hashlib.sha256(' in BEGIN


def test_recovery_requires_fresh_core_authorization_before_filesystem_access():
    assert 'authorize_recovery(row, "recover_begin") is not True' in SRC
    assert SRC.index('authorize_recovery(row, "recover_begin")') < SRC.index('adapter.work(')


def test_unbound_staging_entry_is_quarantined_not_unlinked():
    assert "PreparedBeginQuarantineRequired" in SRC
    assert "staging entry exists but PREPARED intent has no trusted inode" in SRC
    assert "work.unlink_regular(parent_fd, leaf, recorded)" in SRC


def test_recovery_unlinks_only_exact_recorded_identity_and_flushes_parent():
    assert "actual != recorded" in SRC
    assert "work.unlink_regular(parent_fd, leaf, recorded)" in SRC
    assert "work.flush_directory(parent_fd)" in SRC


def test_store_persists_locator_and_identity_in_prepared_intent():
    assert "upload_id TEXT NOT NULL UNIQUE" in STORE
    assert "staging_parent TEXT NOT NULL, staging_leaf TEXT NOT NULL" in STORE
    assert "def record_begin_staging_identity(" in STORE
    assert "def get_intent(" in STORE


def test_no_pathname_cleanup_fallback():
    assert "pathlib" not in SRC
    assert "os.path." not in SRC
