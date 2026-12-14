"""Static red-gate contract tests; execution requires approved Python runner."""
from pathlib import Path

SOURCE = Path(__file__).parents[1] / "04_CODE" / "sandbox_upload_handle_chunk_lifecycle_v1.py"


def test_chunk_writer_uses_shared_lock_and_fresh_authorization():
    text = SOURCE.read_text(encoding="utf-8")
    assert "PosixWorkHandle.lock_upload" in text
    assert "load_and_authorize()" in text
    assert "validate_v2_location(row)" in text


def test_chunk_writer_flushes_before_ledger_acceptance():
    text = SOURCE.read_text(encoding="utf-8")
    start = text.index("written = work.write_at")
    assert text.index("work.flush_file(fd)", start) < text.index("ledger.accept_chunk", start)


def test_chunk_retry_discards_uncommitted_tail_by_handle():
    text = SOURCE.read_text(encoding="utf-8")
    assert "work.truncate_fd(fd, offset)" in text
    assert "os.fstat(fd).st_size" in text
    assert "work.open_regular(" in text


def test_no_path_authority_or_path_opening():
    text = SOURCE.read_text(encoding="utf-8")
    forbidden = ("Path(", "open(", "os.open(", ".resolve(", "staging_path")
    assert not any(token in text for token in forbidden)

def test_chunk_geometry_matches_declared_size_and_index():
    text = SOURCE.read_text(encoding="utf-8")
    assert "calculated_chunks = 0 if expected_bytes == 0" in text
    assert "offset != min(next_index * chunk_size, expected_bytes)" in text
    assert "expected_length = min(chunk_size, expected_bytes - offset)" in text
    assert "len(payload) != expected_length" in text


def test_chunk_replay_matches_exact_index_offset_and_expected_length():
    text = SOURCE.read_text(encoding="utf-8")
    assert "old_offset != chunk_index * chunk_size" in text
    assert "old_length != expected_old_length" in text
    assert "chunk_index >= next_index" in text
