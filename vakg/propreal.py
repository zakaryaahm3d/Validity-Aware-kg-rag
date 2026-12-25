"""P5 on real citations: which papers does a retraction put at risk?

Compares the citation-link baseline (I5: flag every citing paper) with a dependence gate.
The gate here is a text proxy (section and wording). The real gate is the reviewer's
`relies_on` label (Sheet 1), so `score_sheet` measures how good the proxy is against it.
"""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

BACKGROUND = re.compile(r"intro|background|overview", re.I)
CUES = re.compile(r"\b(based on|according to|consistent with|in line with|as (?:previously )?(?:reported|described|shown|demonstrated)|"
                  r"previously (?:reported|shown|demonstrated|identified|described)|we (?:used|selected|chose|followed|adopted)|"
                  r"was (?:used|selected|chosen)|were (?:used|selected|chosen)|identified by|validated|confirmed|"
                  r"target(?:s|ed)? (?:of|by)|reported that|showed that|demonstrated that)\b", re.I)


def proxy_relies_on(section, sentence):
    """True if the citing sentence looks like it builds on the cited finding."""
    return not BACKGROUND.search(section or "") and CUES.search(sentence or "") is not None


def flagged_papers(citations_jsonl):
    """Citing papers published before the cited paper's notice date, by flagger."""
    link, gated = defaultdict(set), defaultdict(set)
    n_pairs = 0
    for line in Path(citations_jsonl).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        c = json.loads(line)
        on = c.get("cited_rw_retracted_on")
        if not on or c.get("cites_after_notice"):
            continue
        key = c["cited_pmid"] or c["cited_doi"]
        n_pairs += 1
        link[c["citing_pmid"]].add(key)
        if proxy_relies_on(c["section"], c["sentence"]):
            gated[c["citing_pmid"]].add(key)
    return {"citation_pairs_before_notice": n_pairs, "link": link, "gated": gated}


def summary(citations_jsonl):
    r = flagged_papers(citations_jsonl)
    return {"citation_pairs_before_notice": r["citation_pairs_before_notice"],
            "papers_flagged_by_link": len(r["link"]), "papers_flagged_by_proxy_gate": len(r["gated"]),
            "share_kept_by_gate": len(r["gated"]) / len(r["link"]) if r["link"] else 0.0}


def score_sheet(sheet_csv, label_col="label (relies_on/mentions/disputes/unclear)"):
    """Precision, recall and F1 of the proxy against the reviewer's relies_on labels."""
    tp = fp = fn = tn = 0
    with open(sheet_csv, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            label = (row.get(label_col) or "").strip().lower()
            if not label:
                continue
            pred, gold = proxy_relies_on(row["section"], row["sentence"]), label == "relies_on"
            tp += pred and gold
            fp += pred and not gold
            fn += (not pred) and gold
            tn += (not pred) and not gold
    p, r = (tp / (tp + fp) if tp + fp else 0.0), (tp / (tp + fn) if tp + fn else 0.0)
    return {"labelled": tp + fp + fn + tn, "precision": p, "recall": r,
            "f1": 2 * p * r / (p + r) if p + r else 0.0, "tp": tp, "fp": fp, "fn": fn, "tn": tn}
