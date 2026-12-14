"""Static contract for atomic ledger publication plan construction."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "04_CODE" / "sandbox_upload_ledger_publish_plan_v2.py"


class LedgerPublishPlanContract(unittest.TestCase):
    def test_fresh_row_validation_and_core_authorization(self):
        source = SOURCE.read_text(encoding="utf-8")
        self.assertIn("ledger.get(upload_id)", source)
        self.assertIn("validate_v2_location(row)", source)
        self.assertIn("authorize_row(row)", source)
        self.assertIn("received_bytes", source)
        self.assertIn("next_index", source)

    def test_completed_state_and_identity_are_one_transaction(self):
        source = SOURCE.read_text(encoding="utf-8")
        body = source.split("def persist_completed(", 1)[1]
        self.assertIn("BEGIN IMMEDIATE", body)
        self.assertIn("final_device=?,final_inode=?", body)
        self.assertIn("state='COMPLETED'", body)
        self.assertIn("ledger.audit(", body)
        self.assertIn("WHERE upload_id=? AND state='FINALIZING'", body)
        self.assertIn("if changed != 1:", body)
        self.assertIn("reserved_bytes=reserved_bytes-?,active_uploads=active_uploads-1", body)
        self.assertIn("if released != 1:", body)
        self.assertIn("WHERE canonical_work_id=? AND reserved_bytes>=? AND active_uploads>=1", body)
        self.assertIn("connection.commit()", body)
        self.assertNotIn("Path(", body)
        self.assertNotIn("open(", body)


if __name__ == "__main__":
    unittest.main()
