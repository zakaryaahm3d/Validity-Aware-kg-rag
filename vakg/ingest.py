"""P1: corpus, retraction labels, citations."""
import csv
from collections import Counter

def count_subtopics(csv_path, keywords):
    """Rough screen: retraction notices whose title or subject contains each keyword."""
    totals, with_id = Counter(), Counter()
    missing = {"", "0", "unavailable"}
    with open(csv_path, newline="", encoding="utf-8-sig", errors="replace") as f:
        for row in csv.DictReader(f):
            if (row.get("RetractionNature") or "").strip().lower() != "retraction":
                continue
            hay = f"{row.get('Title', '')} {row.get('Subject', '')}".lower()
            ok = any((row.get(k) or "").strip().lower() not in missing
                     for k in ("OriginalPaperPubMedID", "OriginalPaperDOI"))
            for kw in keywords:
                if kw.lower() in hay:
                    totals[kw] += 1
                    with_id[kw] += ok
    return {kw: (totals[kw], with_id[kw]) for kw in keywords}


def ingest_corpus(query):
    raise NotImplementedError("TODO P1: PubMed/PMC download, Retraction Watch match, citations")
