import csv
import json
import tempfile
import unittest
from pathlib import Path

from vakg.extract import chunks, extract_paper, parse_claims, run_pilot, validate
from vakg.labelling import propagation_sheet

TEXT = "Knockdown of X reduced growth in AGS cells. We also saw apoptosis."


def fake_model(prompt):
    raw = json.dumps([
        {"text": "X knockdown reduces growth", "source_sentence": "Knockdown of X reduced growth in AGS cells."},
        {"text": "invented", "source_sentence": "This sentence is not in the paper."},
        {"text": "no source"}])
    return "Here you go:\n" + raw, 100, 50


class ExtractTest(unittest.TestCase):
    def test_parse_and_validate(self):
        self.assertIsNone(parse_claims("no json here"))
        self.assertEqual(parse_claims('text [{"a": 1}] more'), [{"a": 1}])
        kept, bad = validate(parse_claims(fake_model("x")[0]), TEXT)
        self.assertEqual(len(kept), 1)
        self.assertEqual(dict(bad), {"source_sentence_not_in_text": 1, "malformed": 1})

    def test_whitespace_and_case_are_ignored(self):
        kept, _ = validate([{"text": "t", "source_sentence": "knockdown  of X\nreduced growth in AGS cells."}], TEXT)
        self.assertEqual(len(kept), 1)

    def test_chunking(self):
        text = " ".join(["Sentence number one is here."] * 400)
        parts = chunks(text, 1000)
        self.assertTrue(all(len(p) <= 1000 for p in parts) and len(parts) > 5)

    def test_extract_paper_skips_methods_and_counts(self):
        claims, st = extract_paper({"Methods": "ignored", "Results": TEXT}, fake_model, template="{section_text}")
        self.assertEqual((len(claims), st["calls"], st["tokens_in"]), (1, 1, 100))
        self.assertEqual(st["source_sentence_not_in_text"], 1)

    def test_run_pilot_writes_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            ft = Path(tmp) / "ft.jsonl"
            ft.write_text("\n".join(json.dumps({"pmcid": f"PMC{i}", "sections": {"Results": TEXT}}) for i in range(5)))
            stats = run_pilot(ft, Path(tmp) / "o", fake_model, n=3, check_n=2)
            self.assertEqual((stats["papers"], stats["claims_kept"]), (3, 3))
            with open(Path(tmp) / "o" / "check_sample.csv", encoding="utf-8") as fh:
                rows = list(csv.reader(fh))
            self.assertEqual(len(rows), 3)                       # header plus 2

    def test_propagation_sheet_hides_retraction_info(self):
        base = {"section": "Intro", "sentence": "A sentence long enough to be kept in the sheet.", "citing_pmid": "1", "citing_date": "2020-01-01", "cited_doi": "",
                "cites_after_notice": False}
        cites = [dict(base, cited_pmid="9", cited_rw_retracted_on="2019-01-01")] + \
                [dict(base, cited_pmid=str(i), cited_rw_retracted_on="") for i in range(50, 60)]
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "c.jsonl"
            src.write_text("\n".join(json.dumps(c) for c in cites))
            r = propagation_sheet(src, Path(tmp) / "o", n_control=4)
            self.assertEqual(r, {"cites_retracted": 1, "of_which_after_notice": 0, "control": 4})
            sheet = (Path(tmp) / "o" / "propagation_sheet.csv").read_text(encoding="utf-8")
            self.assertNotIn("2019-01-01", sheet)
            self.assertNotIn("retract", sheet.lower().replace("retraction", ""))


if __name__ == "__main__":
    unittest.main()
