"""Static contract checks for handle-only abort and restart recovery."""
from pathlib import Path

SRC = Path(__file__).parents[1] / "04_CODE" / "sandbox_upload_handle_abort_recovery_v1.py"
TEXT = SRC.read_text(encoding="utf-8")


def test_abort_uses_shared_lock_and_fresh_core_authorization():
    assert "PosixWorkHandle.lock_upload" in TEXT
    assert '_require_authorized(authorize_abort, row, "abort")' in TEXT
    assert 'ledger.transition(upload_id, "UPLOADING", "ABORTING"' in TEXT


def test_abort_cleanup_is_identity_checked_and_quota_release_is_exactly_once():
    assert "work.unlink_regular(staging_fd, sl, staging_identity)" in TEXT
    assert 'current["state"] != "ABORTING"' in TEXT
    assert "state='ABORTED' WHERE upload_id=? AND state='ABORTING'" in TEXT
    assert 'ledger.audit(connection, "ABORTED"' in TEXT
    assert 'WHERE canonical_work_id=? AND reserved_bytes>=? AND active_uploads>=1' in TEXT


def test_aborting_recovery_requires_explicit_recovery_authority():
    assert '_require_authorized(authorize_recovery, row, "recover_abort")' in TEXT
    assert 'row.get("state") != "ABORTING"' in TEXT


def test_finalizing_recovery_is_handle_only_and_no_replace():
    assert '_require_authorized(authorize_recovery, row, "recover_finalize")' in TEXT
    assert "work.promote_no_replace(" in TEXT
    assert "expected_identity=staging_identity" in TEXT
    assert "work.digest_fd" in TEXT


def test_completion_is_atomic_with_identity_audit_and_exact_quota_release():
    assert "BEGIN IMMEDIATE" in TEXT
    assert "final_device=?,final_inode=?" in TEXT
    assert 'ledger.audit(connection, "COMPLETED"' in TEXT
    assert "reserved_bytes=reserved_bytes-?,active_uploads=active_uploads-1" in TEXT
    assert 'WHERE canonical_work_id=? AND reserved_bytes>=? AND active_uploads>=1' in TEXT


def test_no_pathlib_or_path_based_filesystem_authority():
    assert "pathlib" not in TEXT
    assert "Path(" not in TEXT
    assert "open(" not in TEXT

def test_unrecorded_destination_pair_requires_same_hardlink_identity():
    assert "POSIX promote_no_replace is an atomic hard-link, not rename" in TEXT
    assert "staging_identity_now != final_identity" in TEXT
    assert 'recorded == (None, None)' in TEXT
