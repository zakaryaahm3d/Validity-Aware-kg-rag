import unittest
from datetime import date as D

from vakg.benchmark import as_of_pair, split_by_paper, time_travel_candidates
from vakg.evaluate import applicability_discrimination, flip_accuracy, poisoning_rate
from vakg.model import Claim
from vakg.propagate import cite_link_flags, compare_flaggers
from vakg.retraction import NoticeIndex, load_notices
from vakg.retrieve import evidence_records
from vakg.toy import toy_graph
from pathlib import Path

FIX = Path(__file__).parent / "fixtures" / "rw_sample.csv"
NOW = D(2025, 1, 1)


class IdeasTest(unittest.TestCase):
    def test_i2_poisoning(self):
        items = [{"correct_without": True, "correct_with": False}, {"correct_without": True, "correct_with": True},
                 {"correct_without": False, "correct_with": False}]
        self.assertEqual(poisoning_rate(items), 0.5)
        self.assertEqual(poisoning_rate([]), 0.0)
        self.assertAlmostEqual(applicability_discrimination([True, True], [True, False]), 0.5)

    def test_i3_validity_boundaries(self):
        g = toy_graph()
        iv = g.status_intervals("A", NOW)
        self.assertEqual([(s, e, st) for s, e, st in iv],
                         [(D(2019, 1, 1), D(2023, 1, 1), "valid"), (D(2023, 1, 1), D(2024, 6, 1), "contested"),
                          (D(2024, 6, 1), None, "retracted")])
        (rec,) = evidence_records(g, ["A"], NOW)
        self.assertEqual((rec["status"], rec["valid_until"], rec["valid_from"]), ("retracted", "2023-01-01", "2019-01-01"))
        (rec,) = evidence_records(g, ["C"], NOW)
        self.assertEqual((rec["status"], rec["valid_until"]), ("valid", None))

    def test_i4_admin_retraction_warns_but_does_not_propagate(self):
        g = toy_graph()
        g.record("A", "reinstated", D(2024, 7, 1), "toy")      # undo the toy retraction
        g.record("A", "retracted_admin", D(2024, 8, 1), "RW:9 Retraction [administrative]")
        self.assertEqual(g.status("A", D(2024, 9, 1)), "retracted_admin")
        self.assertEqual(g.status("B", D(2024, 9, 1)), "valid")   # no propagation from admin retraction
        from vakg.propagate import propagate
        self.assertEqual(propagate(g, D(2024, 9, 1)), {})

    def test_i5_gating_beats_link_flagging(self):
        g = toy_graph()
        g.add_claim(Claim("D", "paper-D", "background mention of drug x", "t", D(2021, 1, 1)))
        g.citations.append(("D", "A", "mentions", 0.8))
        self.assertEqual(set(cite_link_flags(g, NOW)), {"B", "D"})
        cmp = compare_flaggers(g, NOW, gold_affected={"B"})
        self.assertEqual(cmp["citation_link"], (0.5, 1.0))
        self.assertEqual(cmp["gated"], (1.0, 1.0))
        self.assertEqual(g.status("D", NOW), "valid")           # comparison left the ledger untouched

    def test_i6_flip(self):
        pairs = [{"before": "yes", "after": "no", "support_changed": True},
                 {"before": "yes", "after": "yes", "support_changed": True},
                 {"before": "yes", "after": "yes", "support_changed": False},
                 {"before": "yes", "after": "no", "support_changed": False}]
        r = flip_accuracy(pairs)
        self.assertEqual((r["accuracy"], r["flip_recall"], r["false_flip_rate"]), (0.5, 0.5, 0.5))

    def test_i1_time_travel(self):
        index = NoticeIndex(load_notices(FIX)[0])
        papers = [{"pmid": "100001", "doi": "", "published": "2020-05-01"},     # retracted 2024-03-15
                  {"pmid": "100001", "doi": "", "published": "2025-01-01"},     # published after snapshot
                  {"pmid": "100006", "doi": "", "published": "2019-01-01"},     # retracted 2022 (before snapshot)
                  {"pmid": "900001", "doi": "", "published": "2020-01-01"}]     # is itself a notice record
        got = time_travel_candidates(papers, index, D(2024, 1, 1))
        self.assertEqual([c["pmid"] for c in got], ["100001"])
        self.assertEqual(got[0]["reason_class"], "unreliable")
        before, after = as_of_pair(D(2024, 3, 15), D(2024, 1, 1))
        self.assertEqual((before, after), (D(2024, 2, 14), D(2024, 4, 14)))
        self.assertEqual(as_of_pair(D(2024, 1, 10), D(2024, 1, 1))[0], D(2024, 1, 1))
        self.assertEqual(split_by_paper("100001"), split_by_paper("100001"))
        self.assertEqual({split_by_paper(str(i)) for i in range(200)}, {"dev", "test"})


if __name__ == "__main__":
    unittest.main()
