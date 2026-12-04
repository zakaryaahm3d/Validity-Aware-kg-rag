import tempfile
import unittest
from datetime import date as D
from pathlib import Path

from vakg.evaluate import coverage, precision_recall, retraction_aware_score, stale_leakage
from vakg.ingest import count_subtopics
from vakg.propagate import propagate
from vakg.retrieve import retrieve
from vakg.toy import toy_graph

NOW = D(2025, 1, 1)


class CoreTest(unittest.TestCase):
    def setUp(self):
        self.g = toy_graph()

    def test_status_over_time(self):
        self.assertEqual(self.g.status("A", D(2022, 1, 1)), "valid")
        self.assertEqual(self.g.status("A", D(2023, 6, 1)), "contested")
        self.assertEqual(self.g.status("A", NOW), "retracted")

    def test_reinstatement(self):
        self.g.record("A", "reinstated", D(2025, 2, 1), "toy")
        self.assertEqual(self.g.status("A", D(2025, 3, 1)), "contested")

    def test_retracted_source_loses_its_effect_until_reinstated(self):
        self.g.record("C", "retracted", D(2024, 1, 1), "toy")
        self.g.record("C", "reinstated", D(2024, 3, 1), "toy")
        self.assertEqual(self.g.status("A", D(2024, 2, 1)), "valid")
        self.assertEqual(self.g.status("A", D(2024, 4, 1)), "contested")

    def test_propagation_only_flags_at_risk(self):
        self.assertEqual(propagate(self.g, NOW), {"B": 0.9})
        self.assertEqual(self.g.status("B", NOW), "at_risk")

    def test_retrieval_excludes_stale_support(self):
        propagate(self.g, NOW)
        out = retrieve(self.g, "does drug x reduce tumour growth", NOW)
        self.assertEqual(out["support"], ["C"])
        self.assertFalse(out["abstain"])

    def test_metrics(self):
        naive = {"abstained": False, "support": ["A", "C"], "warned": []}
        self.assertEqual(stale_leakage(self.g, [naive], NOW), 1.0)
        self.assertEqual(retraction_aware_score(self.g, naive, NOW), 0.5)
        self.assertEqual(coverage([naive, {"abstained": True}]), 0.5)
        self.assertEqual(precision_recall(["A", "B"], ["A"]), (0.5, 1.0))

    def test_count_subtopics(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "rw.csv"
            p.write_text("Title,Subject,RetractionNature,OriginalPaperDOI,OriginalPaperPubMedID\n"
                         "Glioma a,x,Retraction,unavailable,123\n"
                         "Glioma b,x,Correction,10.1/x,1\n"
                         "Glioma c,x,Retraction,,0\n", encoding="utf-8")
            self.assertEqual(count_subtopics(p, ["glioma"]), {"glioma": (2, 1)})


if __name__ == "__main__":
    unittest.main()
