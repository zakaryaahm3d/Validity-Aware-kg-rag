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


# Rough screens on notice titles only. Review before relying on any number.
RNA_PATTERN = (r"\bmi(?:cro)?rnas?\b|\bmir-?\d|\blnc\s?rnas?\b|long non-?coding rna|"
               r"\bcirc\s?rnas?\b|(?<![a-z])circ[_-]?\d|\blinc-?(?:rna|\d)|circular rna|\bnon-?coding rna")
CANCER_PATTERNS = {
    "gastric": r"gastric|stomach",
    "liver": r"hepatocellular|liver cancer|hepatoma",
    "lung": r"lung cancer|nsclc|lung adenocarcinoma|non-small[ -]cell lung",
    "colorectal": r"colorectal|colon cancer",
    "breast": r"breast cancer",
    "glioma": r"glioma|glioblastoma",
    "osteosarcoma": r"osteosarcoma",
    "pancreatic": r"pancrea",
    "prostate": r"prostate",
    "ovarian": r"ovarian",
}


def count_cross(csv_path, topic_pattern=RNA_PATTERN, groups=CANCER_PATTERNS):
    """Retraction notices with an original ID whose title matches topic_pattern, split by group.

    Each paper counts once in `all`; a title can fall in several groups.
    Returns {name: (n, n_unreliable)}; unreliable = reason class from retraction.py.
    """
    import re
    from .retraction import load_notices
    notices, _ = load_notices(csv_path)
    topic = re.compile(topic_pattern, re.I)
    pats = {g: re.compile(p, re.I) for g, p in groups.items()}
    out = {"all": [0, 0], **{g: [0, 0] for g in groups}}
    for n in notices:
        if n.status != "retracted" or not (n.orig_doi or n.orig_pmid) or not topic.search(n.title):
            continue
        keys = ["all"] + [g for g, p in pats.items() if p.search(n.title)]
        for k in keys:
            out[k][0] += 1
            out[k][1] += n.reason_class == "unreliable"
    return {k: tuple(v) for k, v in out.items()}
