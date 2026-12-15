"""Static schema-contract guard for the V4 audit provenance migration."""
from pathlib import Path

SOURCE = (
    Path(__file__).parents[1]
    / "04_CODE"
    / "sandbox_upload_ledger_v2_store_candidate.py"
).read_text(encoding="utf-8")


def test_v4_reopen_validates_all_required_audit_authority_columns():
    assert "if version == self.SCHEMA_VERSION:" in SOURCE
    for field in (
        "grant_id", "session_id", "mapping_id", "mapping_version",
        "policy_version", "revocation_epoch", "expires_at",
    ):
        assert f'"{field}"' in SOURCE
    assert "incompatible V4 audit provenance schema" in SOURCE


def test_v3_migration_adds_missing_authority_columns_before_new_audit_writes():
    assert 'if version == 3:' in SOURCE
    assert 'ALTER TABLE audit ADD COLUMN ' in SOURCE
    assert 'conn.execute("PRAGMA user_version=4")' in SOURCE
    assert 'CREATE TRIGGER IF NOT EXISTS audit_require_authority_v4' in SOURCE
