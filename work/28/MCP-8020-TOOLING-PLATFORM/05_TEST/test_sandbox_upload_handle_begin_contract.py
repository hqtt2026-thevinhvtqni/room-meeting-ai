"""Static red-gate contract tests for handle-only begin."""
from pathlib import Path

SOURCE = Path(__file__).parents[1] / "04_CODE" / "sandbox_upload_handle_begin_v1.py"


def test_begin_uses_idempotency_lock_and_fresh_core_authorization():
    text = SOURCE.read_text(encoding="utf-8")
    assert "PosixWorkHandle.lock_upload" in text
    assert "authorize_begin(request)" in text
    assert "ledger.by_key(" in text


def test_staging_is_exclusive_handle_created_and_directory_flushed():
    text = SOURCE.read_text(encoding="utf-8")
    assert "work.create_exclusive(" in text
    assert "work.flush_file(fd)" in text
    assert "work.flush_directory(staging_fd)" in text


def test_v2_identity_and_logical_paths_are_inserted_with_session_row():
    text = SOURCE.read_text(encoding="utf-8")
    for token in ("staging_device", "staging_inode", "destination_parent",
                  "destination_leaf", "location_schema_version", "VERIFIED_V2"):
        assert token in text
    assert "ledger.begin(row" in text


def test_failed_ledger_insert_cleans_only_created_identity():
    text = SOURCE.read_text(encoding="utf-8")
    assert "work.unlink_regular(staging_fd, staging_leaf, created_identity)" in text


def test_legacy_absolute_paths_are_never_authority():
    text = SOURCE.read_text(encoding="utf-8")
    assert '"<LEGACY_PATH_BLOCKED>"' in text
    forbidden = ("Path(", "os.open(", ".resolve(", "open(")
    assert not any(token in text for token in forbidden)



def test_idempotent_retry_requires_same_full_core_authority_binding():
    text = SOURCE.read_text(encoding="utf-8")
    for field in ("grant_id", "principal_id", "session_id", "canonical_work_id",
                  "sandbox_work_id", "mapping_id", "mapping_version",
                  "expires_at", "policy_version", "revocation_epoch"):
        assert field in text
    assert "idempotent session authority binding changed" in text


def test_chunk_count_is_derived_from_declared_size():
    text = SOURCE.read_text(encoding="utf-8")
    assert "calculated_chunks = 0 if expected == 0" in text
    assert "chunk_count does not match declared size and chunk_size" in text



def test_staging_parent_is_flushed_after_creation_before_file_create():
    text = SOURCE.read_text(encoding="utf-8")
    create_dir = text.index('work.parent(staging_parent, create=True)')
    flush_root = text.index('work.flush_directory(work_root_fd)')
    create_file = text.index('work.create_exclusive(staging_fd')
    assert create_dir < flush_root < create_file

def test_failed_insert_cleanup_flushes_staging_parent():
    text = SOURCE.read_text(encoding="utf-8")
    cleanup = text.index("work.unlink_regular(staging_fd, staging_leaf, created_identity)")
    flush = text.index("work.flush_directory(staging_fd)", cleanup)
    assert cleanup < flush
