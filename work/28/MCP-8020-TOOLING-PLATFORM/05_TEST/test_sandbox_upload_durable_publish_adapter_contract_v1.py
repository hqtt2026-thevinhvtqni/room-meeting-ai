"""Static contract for fresh-plan handle-only durable publication bridge."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "04_CODE" / "sandbox_upload_durable_publish_adapter_v1.py"


class AdapterBridgeContract(unittest.TestCase):
    def test_resolve_and_authorize_occurs_under_lock_before_handle_open(self):
        source = BRIDGE.read_text(encoding="utf-8")
        body = source.split("def publish_in_work(", 1)[1]
        self.assertIn("PosixWorkHandle.lock_upload(", body)
        self.assertIn("plan = resolve_and_authorize()", body)
        self.assertLess(body.index("plan = resolve_and_authorize()"), body.index("adapter.work("))
        self.assertIn("PublishPlan", body)
        self.assertNotIn("Path(", body)
        self.assertNotIn("os.link(", body)
        self.assertNotIn("open(", body)

    def test_plan_binds_all_persist_callbacks_and_identity(self):
        source = BRIDGE.read_text(encoding="utf-8")
        self.assertIn("staging_identity: tuple[int, int]", source)
        self.assertIn("persist_finalizing: Callable", source)
        self.assertIn("persist_published_identity: Callable", source)
        self.assertIn("persist_published_identity=plan.persist_published_identity", source)
        self.assertIn("persist_completed: Callable", source)
        self.assertIn("work.parent(dst_parent, create=False)", source)
        self.assertIn("fresh Core grant/revocation-epoch authorization", source)


if __name__ == "__main__":
    unittest.main()
