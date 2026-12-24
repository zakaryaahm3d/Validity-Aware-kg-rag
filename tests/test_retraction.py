import unittest
from datetime import date as D
from pathlib import Path

from vakg.ingest import count_cross
from vakg.model import Claim, Graph
from vakg.retraction import (NoticeIndex, apply_notices, load_notices, norm_doi, norm_pmid,
                             parse_date, reason_class)

FIX = Path(__file__).parent / "fixtures" / "rw_sample.csv"


class RetractionTest(unittest.TestCase):
    def setUp(self):
        self.notices, self.stats = load_notices(FIX)
        self.index = NoticeIndex(self.notices)

    def test_normalisers(self):
        self.assertEqual(norm_doi("https://doi.org/10.1000/ABC"), "10.1000/abc")
        self.assertEqual(norm_doi("doi:10.1000/abc"), "10.1000/abc")
        for bad in ("", "Unavailable", "unavailable", "0", None, "not-a-doi"):
            self.assertIsNone(norm_doi(bad))
        self.assertEqual(norm_pmid("0012"), "12")
        for bad in ("", "0", None, "abc"):
            self.assertIsNone(norm_pmid(bad))
        self.assertEqual(parse_date("3/15/2024 0:00"), D(2024, 3, 15))
        self.assertIsNone(parse_date("not a date"))

    def test_reason_classes(self):
        self.assertEqual(reason_class(["Falsification/Fabrication of Data", "Paper Mill"]), "unreliable")
        self.assertEqual(reason_class(["Duplication of Article", "Authorship Issues"]), "administrative")
        self.assertEqual(reason_class(["Duplication of Image"]), "unreliable")
        self.assertEqual(reason_class(["Duplication of Data"]), "administrative")
        self.assertEqual(reason_class(["Something New"]), "unclear")
        self.assertEqual(reason_class([]), "unclear")
        self.assertEqual(reason_class(["Duplication of Article", "Something New"]), "unclear")

    def test_load_stats(self):
        s = self.stats
        self.assertEqual((s["rows"], s["unknown_nature"], s["bad_date"]), (7, 1, 1))
        self.assertEqual(s["no_original_id"], 1)
        self.assertEqual(s["status:reinstated"], 1)

    def test_matching(self):
        self.assertEqual(self.index.lookup(pmid="100001")[1], "pmid")
        n, how = self.index.lookup(pmid="100001", doi="10.1000/P1")
        self.assertEqual((len(n), how), (1, "pmid+doi"))
        n, how = self.index.lookup(doi="HTTPS://doi.org/10.1000/P2")
        self.assertEqual((len(n), how), (2, "doi"))
        self.assertEqual([x.status for x in n], ["retracted", "reinstated"])
        self.assertEqual(self.index.lookup(pmid="0", doi="unavailable"), ([], None))
        self.assertTrue(self.index.is_notice(pmid="900001"))
        self.assertTrue(self.index.is_notice(doi="10.1000/N1"))
        self.assertFalse(self.index.is_notice(pmid="100001"))

    def test_ledger_events(self):
        g = Graph()
        for cid, pid in [("c1", "p1"), ("c2", "p2"), ("c3", "p3"), ("c4", "p9")]:
            g.add_claim(Claim(cid, pid, "t", "t", D(2020, 1, 1)))
        papers = {"p1": {"pmid": "100001"}, "p2": {"doi": "10.1000/p2"}, "p3": {"pmid": "100003"},
                  "p9": {"pmid": "424242"}, "pn": {"pmid": "900001"}}
        rep = apply_notices(g, papers, self.index)
        self.assertEqual((rep["unmatched_papers"], rep["notice_record_in_corpus"]), (1, 1))
        self.assertEqual(g.status("c1", D(2024, 3, 14)), "valid")
        self.assertEqual(g.status("c1", D(2024, 3, 16)), "retracted")
        self.assertEqual(g.status("c2", D(2023, 8, 1)), "retracted_admin")   # duplicate publication only
        self.assertEqual(g.status("c2", D(2023, 10, 1)), "valid")      # reinstated
        self.assertEqual(g.status("c3", D(2022, 6, 1)), "concern")
        self.assertEqual(g.status("c4", D(2025, 1, 1)), "valid")
        self.assertIn("[unreliable]", g.ledger[0].cause)

    def test_topic_pattern_variants(self):
        import re
        from vakg.ingest import RNA_PATTERN
        for title in ("LINC00152 drives growth", "hsa_circ_0001 in cells", "miR-21 targets", "MicroRNAs in", "LncRNA-X"):
            self.assertTrue(re.search(RNA_PATTERN, title, re.I), title)
        for title in ("Samir-style cohort", "Cardiology trial"):
            self.assertFalse(re.search(RNA_PATTERN, title, re.I), title)

    def test_count_cross(self):
        out = count_cross(FIX)
        self.assertEqual(out["all"], (2, 1))   # rows 1 and 2; row 4 has no ID; 5 is a concern
        self.assertEqual(out["gastric"], (1, 1))
        self.assertEqual(out["glioma"], (1, 0))
        self.assertEqual(out["lung"], (0, 0))


if __name__ == "__main__":
    unittest.main()


class PubmedLinkTest(unittest.TestCase):
    def test_second_source_fills_gaps_without_duplicates(self):
        from vakg.retraction import merge_notices, notices_from_pubmed_links
        rw, _ = load_notices(FIX)
        papers = [{"pmid": "100001", "doi": "10.1000/p1", "title": "in RW", "links": [("RetractionIn", "555")]},
                  {"pmid": "777", "doi": "10.9/x", "title": "only PubMed", "links": [("RetractionIn", "888"), ("Cites", "1")]},
                  {"pmid": "778", "doi": "", "title": "no notice record", "links": [("RetractionIn", "999")]}]
        recs = {"555": {"published": "2024-03-15", "doi": ""}, "888": {"published": "2025-05-05", "doi": "10.9/n"}}
        extra = notices_from_pubmed_links(papers, recs)
        self.assertEqual(len(extra), 3)
        merged = merge_notices(rw, extra)
        self.assertEqual(len(merged), len(rw) + 2)          # the paper already in RW is not duplicated
        idx = NoticeIndex(merged)
        n, how = idx.lookup(pmid="777")
        self.assertEqual((n[0].date, n[0].status, n[0].reason_class), (D(2025, 5, 5), "retracted", "unclear"))
        self.assertIsNone(idx.lookup(pmid="778")[0][0].date)  # undated: kept, but apply_notices skips it
