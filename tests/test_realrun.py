import csv
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from vakg import llmrun, propreal, realrun, rules
from vakg.model import Claim, Graph


def toy():
    g = Graph()
    g.add_claim(Claim("p1:0", "p1", "miR-21 promotes tumour growth in gastric cancer cells.", "s", date(2020, 1, 1)))
    g.add_claim(Claim("p2:0", "p2", "miR-21 inhibition reduces tumour growth in gastric cancer.", "s", date(2021, 1, 1)))
    g.add_claim(Claim("p3:0", "p3", "lncRNA H19 is upregulated in liver cancer.", "s", date(2021, 6, 1)))
    g.record("p1:0", "retracted", date(2022, 5, 1), "RW:1 [unreliable]", recorded_at=date(2022, 5, 1))
    return g


class RulesTest(unittest.TestCase):
    def test_keeps_findings_and_drops_background(self):
        got = rules.paper_claims(
            "miR-21 was significantly upregulated in gastric cancer tissue and promoted cell growth. "
            "Cancer is a major cause of death worldwide and remains a challenge for clinicians today.", {})
        self.assertEqual(len(got), 1)
        self.assertTrue(got[0]["text"].startswith("miR-21 was significantly"))

    def test_drops_sentences_ending_in_a_citation_marker(self):
        self.assertEqual(rules.paper_claims("", {"Discussion": "miR-34a has been reported to suppress growth of tumours in lung cancer [12]."}), [])


class RetrievalTest(unittest.TestCase):
    def test_validity_aware_search_drops_retracted_after_notice_only(self):
        g = toy()
        idx = realrun.Index(g)
        pool_before = idx.search("miR-21 tumour growth gastric cancer", date(2022, 4, 1))
        pool_after = idx.search("miR-21 tumour growth gastric cancer", date(2022, 7, 1))
        before = realrun.valid_rag(g, pool_before, date(2022, 4, 1))["support"]
        after = realrun.valid_rag(g, pool_after, date(2022, 7, 1))["support"]
        self.assertIn("p1:0", before)
        self.assertNotIn("p1:0", after)
        self.assertIn("p1:0", realrun.plain_rag(pool_after)["support"])      # plain retrieval keeps it
        self.assertIn(("p1:0", "retracted"), realrun.valid_rag(g, pool_after, date(2022, 7, 1))["warnings"])

    def test_claims_after_the_date_are_invisible(self):
        idx = realrun.Index(toy())
        ids = [c for c, _ in idx.search("liver cancer H19 upregulated", date(2021, 1, 1))]
        self.assertNotIn("p3:0", ids)


class PropTest(unittest.TestCase):
    def test_proxy_gate(self):
        self.assertFalse(propreal.proxy_relies_on("Introduction", "As previously reported, miR-21 is up [3]."))
        self.assertTrue(propreal.proxy_relies_on("Results", "Based on a previous study, we selected miR-21 [3]."))
        self.assertFalse(propreal.proxy_relies_on("Discussion", "Many cancers are common [3]."))

    def test_flags_and_score(self):
        with tempfile.TemporaryDirectory() as d:
            rows = [
                {"section": "Results", "sentence": "We selected miR-21 based on [3].", "cited_pmid": "9", "cited_doi": "",
                 "citing_pmid": "1", "cited_rw_retracted_on": "2020-01-01", "cites_after_notice": False},
                {"section": "Introduction", "sentence": "Cancer is common [4].", "cited_pmid": "9", "cited_doi": "",
                 "citing_pmid": "2", "cited_rw_retracted_on": "2020-01-01", "cites_after_notice": False},
                {"section": "Results", "sentence": "x", "cited_pmid": "9", "cited_doi": "",
                 "citing_pmid": "3", "cited_rw_retracted_on": "2020-01-01", "cites_after_notice": True}]
            p = Path(d) / "c.jsonl"
            p.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
            s = propreal.summary(p)
            self.assertEqual((s["papers_flagged_by_link"], s["papers_flagged_by_proxy_gate"]), (2, 1))
            sheet = Path(d) / "s.csv"
            with open(sheet, "w", encoding="utf-8", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["id", "section", "sentence", "label (relies_on/mentions/disputes/unclear)"])
                w.writerow([1, "Results", "We selected miR-21 based on [3].", "relies_on"])
                w.writerow([2, "Introduction", "Cancer is common [4].", "mentions"])
            self.assertEqual(propreal.score_sheet(sheet)["f1"], 1.0)


class LlmRunTest(unittest.TestCase):
    def test_answers_blind_sheet_and_scoring(self):
        g = toy()
        idx = realrun.Index(g)

        import re

        def call(prompt):   # a fake model that cites every claim whose shown status is not retracted
            if '"status"' in prompt:
                ids = [i for i, st in re.findall(r'"id": "([^"]+)".*?"status": "(\\w+)"', prompt, re.S) if st == "valid"]
            else:
                ids = re.findall(r'"id": "([^"]+)"', prompt)
            return json.dumps({"abstain": not ids, "answer": "yes", "support_ids": ids}), 10, 5
        qs = [{"id": "r1", "kind": "retracted_later", "title": "miR-21 tumour growth gastric cancer",
               "before": date(2022, 4, 1), "after": date(2022, 7, 1)}]
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "a.jsonl"
            llmrun.answer_questions(g, idx, qs, call, out)
            llmrun.answer_questions(g, idx, qs, call, out)      # resume: nothing new
            self.assertEqual(len(out.read_text().splitlines()), 4)
            sc = llmrun.score_answers(g, out)
            self.assertEqual(sc["plain_after"]["relies_on_unusable"]["mean"], 1.0)
            self.assertEqual(sc["valid_after"]["relies_on_unusable"]["mean"], 0.0)
            self.assertEqual(llmrun.blind_sheet(out, d)["rows"], 1)
            sheet = (Path(d) / "answer_sheet.csv").read_text()
            self.assertNotIn("retract", sheet.lower())
            self.assertNotIn("plain", sheet)

    def test_parse_obj(self):
        self.assertEqual(llmrun.parse_obj('text {"a": 1} more'), {"a": 1})
        self.assertIsNone(llmrun.parse_obj("no json"))


if __name__ == "__main__":
    unittest.main()
