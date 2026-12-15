"""Static crash-window checks for durable publication identity binding."""
from pathlib import Path

ROOT = Path(__file__).parents[1] / "04_CODE"
PUBLISH = (ROOT / "sandbox_upload_durable_publish_v1.py").read_text(encoding="utf-8")
ADAPTER = (ROOT / "sandbox_upload_durable_publish_adapter_v1.py").read_text(encoding="utf-8")
STORE = (ROOT / "sandbox_upload_ledger_v2_store_candidate.py").read_text(encoding="utf-8")
RECOVERY = (ROOT / "sandbox_upload_handle_abort_recovery_v2_store_candidate.py").read_text(encoding="utf-8")
BRIDGE = (ROOT / "sandbox_upload_ledger_v2_lifecycle_bridge_candidate.py").read_text(encoding="utf-8")


def test_publish_persists_identity_after_readback_before_staging_unlink():
    assert PUBLISH.index("persist_published_identity(final_identity, final_digest, final_size)") < PUBLISH.index(
        "backend.unlink_regular(staging_parent_fd, staging_leaf, staging_identity)"
    )


def test_store_binds_identity_only_while_finalizing_and_checks_expected_receipt():
    assert "def record_published_identity(" in STORE
    assert 'row["state"] != "FINALIZING"' in STORE
    assert "published receipt does not match declaration" in STORE
    assert "published identity differs from authorized staging inode" in STORE
    assert "UPLOAD_PUBLISHED_IDENTITY_RECORDED" in STORE
    assert "completed identity was not durably recorded before cleanup" in STORE


def test_bridge_exposes_durable_identity_callback():
    assert "persist_published_identity=persist_published_identity" in BRIDGE
    assert "ledger.record_published_identity(" in BRIDGE


def test_recovery_requires_inode_anchor_when_identity_not_recorded():
    assert 'recorded == (None, None) and source_identity != final_identity' in RECOVERY
    assert "unrecorded destination lacks same-inode staging anchor" in RECOVERY
    assert "ledger.record_published_identity(" in RECOVERY
    assert "ledger-bound destination is missing; refusing republish" in RECOVERY
    assert "work.flush_directory(dst)" in RECOVERY


def test_publication_does_not_create_destination_parent_implicitly():
    assert "work.parent(dst_parent, create=False)" in ADAPTER
    assert "work.parent(dp, create=False)" in RECOVERY
