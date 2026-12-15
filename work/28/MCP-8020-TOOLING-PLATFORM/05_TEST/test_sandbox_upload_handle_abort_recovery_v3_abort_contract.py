"""Static guardrails for V3 ABORT crash recovery.

These checks establish source ordering and transaction boundaries only. They do
not replace process-kill, filesystem fault-injection, or concurrent runtime tests.
"""
from pathlib import Path

ROOT = Path(__file__).parents[1] / "04_CODE"
RECOVERY = (ROOT / "sandbox_upload_handle_abort_recovery_v3_store_candidate.py").read_text(encoding="utf-8")
STORE = (ROOT / "sandbox_upload_ledger_v2_store_candidate.py").read_text(encoding="utf-8")
BRIDGE = (ROOT / "sandbox_upload_ledger_v2_lifecycle_bridge_candidate.py").read_text(encoding="utf-8")


def _function(source: str, name: str) -> str:
    start = source.index(f"def {name}(")
    next_def = source.find("\ndef ", start + 1)
    return source[start:] if next_def < 0 else source[start:next_def]


def test_abort_requires_stable_lock_fresh_authority_and_updating_state():
    fn = _function(RECOVERY, "abort_handle_upload_v2")
    assert "PosixWorkHandle.lock_upload" in fn
    assert 'row["state"] == "ABORTED"' in fn
    # Fresh authority must be checked before either terminal idempotency or
    # the UPLOADING-only mutation path; do not require the old combined guard.
    auth = fn.index('authorize_abort(row, "abort")')
    assert auth < fn.index('if row["state"] == "ABORTED":')
    assert auth < fn.index('if row["state"] != "UPLOADING":')
    assert auth < fn.index("transition_abort_intent_v2(")


def test_abort_authorizes_before_returning_idempotent_terminal_result():
    fn = _function(RECOVERY, "abort_handle_upload_v2")
    assert fn.index('authorize_abort(row, "abort")') < fn.index('row["state"] == "ABORTED"')
    assert "fresh Core abort authority context rejected" in fn
    assert "VerifiedUploadAuthorityContext.from_core_result" in fn


def test_abort_checks_no_destination_and_exact_staging_inode_before_intent():
    fn = _function(RECOVERY, "abort_handle_upload_v2")
    assert 'if _identity(dst, dl) is not None' in fn
    assert 'if _identity(src, sl) != identity' in fn
    assert fn.index("staging identity mismatch") < fn.index("transition_abort_intent_v2(")
    assert fn.index("transition_abort_intent_v2(") < fn.index("work.unlink_regular(src, sl, identity)")


def test_abort_cleanup_flushes_parent_before_terminal_ledger_transition():
    fn = _function(RECOVERY, "abort_handle_upload_v2")
    assert fn.index("work.unlink_regular(src, sl, identity)") < fn.index("work.flush_directory(src)")
    assert fn.index("work.flush_directory(src)") < fn.index("persist_abort_terminal_v2(")


def test_abort_recovery_requires_fresh_operation_scoped_authority_and_exact_parent_observation():
    fn = _function(RECOVERY, "recover_aborting_handle_upload_v2")
    assert 'operation="recover_abort"' in fn
    assert "row, _authority = recovery_authorization_v2(" in fn
    assert "authorize=authorize_recovery" in fn
    assert "PosixWorkHandle.lock_upload" in fn
    assert 'if _identity(dst, dl) is not None' in fn
    assert 'with work.parent(sp, create=False) as src:' in fn
    assert 'current = _identity(src, sl)' in fn
    assert "staging inode changed" in fn
    assert fn.index("work.flush_directory(src)") < fn.index("persist_abort_terminal_v2(")


def test_abort_terminal_is_single_transaction_with_conditional_state_and_exact_quota_release():
    fn = _function(STORE, "abort_upload")
    assert 'row["state"] != "ABORTING"' in fn
    assert "state='ABORTED'" in fn and "state='ABORTING'" in fn
    assert "self._release_session_quota(conn, row)" in fn
    assert 'self._audit(conn, "UPLOAD_ABORTED"' in fn
    assert fn.index("state='ABORTED'") < fn.index("self._release_session_quota(conn, row)")


def test_abort_recovery_bridge_rejects_non_aborting_rows_before_terminal_commit():
    fn = _function(BRIDGE, "persist_abort_terminal_v2")
    assert 'row.get("state") != "ABORTING"' in fn
    assert "ledger.abort_upload(upload_id, outcome, authority_context=authority)" in fn
    assert '_fresh_authority(ledger, upload_id, authorize, "abort", "ABORTING")' in fn
