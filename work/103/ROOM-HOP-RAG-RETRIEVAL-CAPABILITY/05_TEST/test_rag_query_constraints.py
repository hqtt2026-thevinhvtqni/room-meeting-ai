import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "04_CODE"))

from rag_query_constraints import extract_query_constraints, filter_results
from rag_retrieval import SearchResult


def result(text, source_id="fixture.md", score=0.5):
    return SearchResult(
        source_id=source_id,
        title=source_id.rsplit("/", 1)[-1],
        chunk_id=f"{source_id}#chunk-1",
        start_line=1,
        end_line=5,
        text=text,
        score=score,
    )


class QueryConstraintExtractionTests(unittest.TestCase):
    def test_extracts_explicit_region(self):
        self.assertEqual(
            extract_query_constraints("tín hiệu quang ONT khu C mạnh bao nhiêu dBm"),
            {"region": "khu c"},
        )

    def test_extracts_branch_location_and_measure_period(self):
        self.assertEqual(
            extract_query_constraints("doanh thu quý 4 của chi nhánh Hà Nội"),
            {
                "branch_location": "hà nội",
                "measure_period": "doanh thu|quý 4",
            },
        )

    def test_unconstrained_query_returns_empty_constraints(self):
        self.assertEqual(extract_query_constraints("RAG là gì?"), {})


class QueryConstraintFilteringTests(unittest.TestCase):
    def test_region_mismatch_is_filtered(self):
        candidate = result("Thảo luận tín hiệu quang ONT yếu ở khu B")
        kept, rejected = filter_results(
            "tín hiệu quang ONT khu C mạnh bao nhiêu dBm", [candidate]
        )
        self.assertEqual(kept, [])
        self.assertEqual(rejected[0]["reasons"], ["REGION_MISMATCH"])

    def test_exact_region_is_retained(self):
        candidate = result("Thảo luận tín hiệu quang ONT yếu ở khu C")
        kept, rejected = filter_results(
            "tín hiệu quang ONT khu C mạnh bao nhiêu dBm", [candidate]
        )
        self.assertEqual(kept, [candidate])
        self.assertEqual(rejected, [])

    def test_missing_branch_location_is_filtered(self):
        candidate = result(
            "Báo cáo doanh thu quý 3. Dự báo quý 4 tăng trưởng ổn định.",
            source_id="docs/bao-cao-doanh-thu.md",
        )
        kept, rejected = filter_results(
            "doanh thu quý 4 của chi nhánh Hà Nội", [candidate]
        )
        self.assertEqual(kept, [])
        self.assertIn("BRANCH_LOCATION_MISMATCH", rejected[0]["reasons"])

    def test_measure_and_period_must_be_in_same_sentence(self):
        candidate = result(
            "Báo cáo doanh thu quý 3. Dự báo quý 4 tăng trưởng ổn định."
        )
        kept, rejected = filter_results(
            "doanh thu quý 4 của chi nhánh Hà Nội", [candidate]
        )
        self.assertEqual(kept, [])
        self.assertIn("MEASURE_PERIOD_NOT_COLOCATED", rejected[0]["reasons"])

    def test_measure_period_colocated_and_location_present_is_retained(self):
        candidate = result(
            "Chi nhánh Hà Nội ghi nhận doanh thu quý 4 tăng 10 phần trăm."
        )
        kept, rejected = filter_results(
            "doanh thu quý 4 của chi nhánh Hà Nội", [candidate]
        )
        self.assertEqual(kept, [candidate])
        self.assertEqual(rejected, [])

    def test_unconstrained_query_preserves_original_ranking(self):
        candidates = [result("RAG retrieval"), result("Core authorization")]
        kept, rejected = filter_results("RAG là gì?", candidates)
        self.assertEqual(kept, candidates)
        self.assertEqual(rejected, [])


if __name__ == "__main__":
    unittest.main()
