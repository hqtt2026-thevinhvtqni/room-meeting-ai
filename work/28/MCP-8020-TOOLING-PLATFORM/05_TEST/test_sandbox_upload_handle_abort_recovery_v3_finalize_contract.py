"""Static guardrails for the exact V3 FINALIZING recovery implementation.

These checks prevent regressions in crash-window ordering; they are not runtime
filesystem race tests and must not be represented as behavioral acceptance.
"""
from pathlib import Path

ROOT = Path(__file__).parents[1] / "04_CODE"
RECOVERY = (ROOT / "sandbox_upload_handle_abort_recovery_v3_store_candidate.py").read_text(encoding="utf-8")
STORE = (ROOT / "sandbox_upload_ledger_v2_store_candidate.py").read_text(encoding="utf-8")
PUBLISH = (ROOT / "sandbox_upload_durable_publish_v1.py").read_text(encoding="utf-8")


def _function(source: str, name: str) -> str:
    marker = f"def {name}("
    start = source.index(marker)
    next_def = source.find("\ndef ", start + len(marker))
    return source[start:] if next_def < 0 else source[start:next_def]


def test_v3_recovery_requires_same_inode_staging_anchor_before_adopting_unrecorded_destination():
    fn = _function(RECOVERY, "recover_finalizing_handle_upload_v2")
    assert 'recorded = (row.get("final_device"), row.get("final_inode"))' in fn
    assert 'recorded == (None, None) and source_identity != final_identity' in fn
    assert "unrecorded destination lacks same-inode staging anchor" in fn
    assert "ledger.record_published_identity(" in fn
    assert "row, _authority = recovery_authorization_v2(" in fn
    assert "authority_context=authority" in fn
    assert "final_identity=final_identity" in fn
    assert "FINALIZING recorded publication identity changed" in RECOVERY
    assert "ledger.complete_upload(" in fn


def test_v3_recovery_refuses_republish_when_ledger_already_binds_missing_destination():
    fn = _function(RECOVERY, "recover_finalizing_handle_upload_v2")
    assert 'recorded != (None, None)' in fn
    assert "ledger-bound destination is missing; refusing republish" in fn


def test_v3_recovery_binds_identity_before_staging_cleanup_and_completion():
    fn = _function(RECOVERY, "recover_finalizing_handle_upload_v2")
    assert fn.index("ledger.record_published_identity(") < fn.index("work.unlink_regular(src, sl, staging_identity)")
    assert fn.index("work.unlink_regular(src, sl, staging_identity)") < fn.index("ledger.complete_upload(")
    assert "work.flush_directory(dst)" in fn
    assert "work.flush_directory(src)" in fn


def test_store_requires_finalizing_and_authorized_staging_inode_for_identity_binding():
    fn = _function(STORE, "record_published_identity")
    assert 'row["state"] != "FINALIZING"' in fn
    assert "published identity differs from authorized staging inode" in fn
    assert "published receipt does not match declaration" in fn
    assert "authority_context=authority" in fn


def test_standalone_digest_only_recovery_helper_is_not_sufficient_to_adopt_an_unbound_file():
    fn = _function(PUBLISH, "inspect_recovery_destination")
    assert "known_final_identity" in fn
    assert "expected_identity=known_final_identity" in fn
    assert "persist_published_identity" not in fn
