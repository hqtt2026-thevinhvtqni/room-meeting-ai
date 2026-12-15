import hashlib
import tempfile
import unittest
from pathlib import Path

from verify_lifecycle_evidence_v02 import (
    resolve_evidence_ref, sha256_file, verify_file_evidence, verify_record_links,
)


class EvidenceIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "run.txt").write_bytes(b"evidence-v1")

    def tearDown(self):
        self.temp.cleanup()

    def test_sha256_uses_file_bytes(self):
        expected = "sha256:" + hashlib.sha256(b"evidence-v1").hexdigest()
        self.assertEqual(sha256_file(self.root / "run.txt"), expected)

    def test_valid_file_reference_resolves(self):
        self.assertEqual(resolve_evidence_ref("file:run.txt", self.root), (self.root / "run.txt").resolve())

    def test_file_digest_matches(self):
        expected = "sha256:" + hashlib.sha256(b"evidence-v1").hexdigest()
        self.assertEqual(verify_file_evidence("file:run.txt", expected, self.root), [])

    def test_file_digest_mismatch_detected(self):
        self.assertIn("evidence_digest_mismatch", verify_file_evidence("file:run.txt", "sha256:" + "0"*64, self.root))

    def test_parent_traversal_rejected(self):
        with self.assertRaises(ValueError):
            resolve_evidence_ref("file:../outside.txt", self.root)

    def test_absolute_path_rejected(self):
        with self.assertRaises(ValueError):
            resolve_evidence_ref("file:/etc/passwd", self.root)

    def test_missing_file_detected(self):
        self.assertIn("evidence_file_missing", verify_file_evidence("file:missing.txt", "sha256:" + "0"*64, self.root))

    def test_unsupported_scheme_rejected(self):
        with self.assertRaises(ValueError):
            resolve_evidence_ref("https://example.invalid/evidence", self.root)

    def test_duplicate_record_id_detected(self):
        rows = [{"record_id":"same","record_type":"candidate_version"},{"record_id":"same","record_type":"candidate_version"}]
        self.assertIn("duplicate_record_id:same", verify_record_links(rows))

    def test_evaluation_candidate_digest_linked(self):
        candidate={"record_id":"c1","record_type":"candidate_version","artifact_digest":"sha256:"+"a"*64}
        evaluation={"record_id":"e1","record_type":"evaluation_report","candidate_ref":"c1","candidate_digest":"sha256:"+"b"*64}
        self.assertIn("evaluation_candidate_digest_mismatch", verify_record_links([candidate,evaluation]))

    def test_gate_requires_matching_candidate(self):
        candidate={"record_id":"c1","record_type":"candidate_version","artifact_digest":"sha256:"+"a"*64}
        evaluation={"record_id":"e1","record_type":"evaluation_report","candidate_ref":"c1","candidate_digest":"sha256:"+"a"*64}
        gate={"record_id":"g1","record_type":"gate_decision","candidate_ref":"c2","evaluation_ref":"e1","decision":"ACCEPT_FOR_STAGING"}
        self.assertIn("gate.candidate_ref:reference_not_found", verify_record_links([candidate,evaluation,gate]))

    def test_promotion_requires_accepted_gate(self):
        evaluation={"record_id":"e1","record_type":"evaluation_report","candidate_ref":"c1","candidate_digest":"sha256:"+"a"*64}
        gate={"record_id":"g1","record_type":"gate_decision","candidate_ref":"c1","evaluation_ref":"e1","decision":"HOLD"}
        promotion={"record_id":"p1","record_type":"promotion_event","gate_decision_ref":"g1","evaluation_ref":"e1","candidate_digest":"sha256:"+"a"*64}
        self.assertIn("promotion_gate_not_accepted", verify_record_links([evaluation,gate,promotion]))

    def test_rollback_requires_known_good_digest(self):
        rollback={"record_id":"r1","record_type":"rollback_event","target_version":"1.0.0","target_digest":"sha256:"+"a"*64}
        self.assertIn("rollback_target_not_found_in_supplied_lineage", verify_record_links([rollback]))


if __name__ == "__main__":
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(EvidenceIntegrityTests))
    raise SystemExit(0 if result.wasSuccessful() else 1)
