"""Work 103 — validation tests for the non-gate Fact Specs V3 draft.

These tests validate faithful transcription of Ka's DOC-063 row dispositions.
They do not freeze labels, authorize Gate C, or change the original V2 set.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT / "04_CODE"
if str(CODE) not in sys.path:
    sys.path.insert(0, str(CODE))

from rag_evidence_support_corpus_eval import validate_fact_specs

FIXTURE = ROOT / "05_TEST" / "EVAL_SET_CORPUS_V4_V3.json"
SPECS = ROOT / "05_TEST" / "EVIDENCE_SUPPORT_FACT_SPECS_V3_DRAFT.json"


class FactSpecsV3DraftTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.specs = json.loads(SPECS.read_text(encoding="utf-8"))
        cls.rows = {row["query_id"]: row for row in cls.specs["rows"]}

    def test_draft_validates_against_frozen_fixture(self):
        validate_fact_specs(self.specs, self.fixture)

    def test_v2_is_not_replaced_and_v3_covers_same_50_queries(self):
        self.assertEqual(self.specs["version"], 3)
        self.assertEqual(len(self.specs["rows"]), 50)
        self.assertEqual(self.specs["supersedes"],
                         "work103.evidence-support-fact-specs.v2; V2 remains immutable and historical")

    def test_q009_supported_is_backed_by_ka_disposition(self):
        row = self.rows["Q009"]
        self.assertEqual(row["ideal_decision"], "SUPPORTED")
        self.assertEqual(row["adjudication"]["independent_reviewer"], "Ka")
        self.assertEqual(row["adjudication"]["independent_decision"], "SUPPORTED")

    def test_q015_q020_q023_are_negation_cases(self):
        for query_id in ("Q015", "Q020", "Q023"):
            with self.subTest(query_id=query_id):
                row = self.rows[query_id]
                self.assertEqual(row["ideal_decision"], "CONTRADICTED")
                self.assertFalse(row["fact"].get("support_patterns"))
                self.assertTrue(row["fact"].get("negation_patterns"))
                self.assertEqual(row["adjudication"]["independent_reviewer"], "Ka")

    def test_q037_remains_pending_source_alignment(self):
        row = self.rows["Q037"]
        self.assertEqual(row["source_alignment"]["status"], "PENDING_DEBT_ES_08")
        self.assertFalse(row["source_alignment"]["approved_alias"])
        self.assertEqual(row["adjudication"]["independent_decision"],
                         "CONDITIONAL_SOURCE_ALIGNMENT_REQUIRED")

    def test_dataset_is_explicitly_not_frozen_or_gate_approved(self):
        self.assertEqual(
            self.specs["adjudication_record"]["status"],
            "PARTIAL_INDEPENDENT_DISPOSITION_PENDING_XU_FREEZE_AND_SOURCE_ALIGNMENT",
        )


if __name__ == "__main__":
    unittest.main()
