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


# ---------------------------------------------------------------------------
# P1 pipeline. PROVISIONAL subtopic: non-coding RNA in cancer (owner to confirm).
RNA_QUERY = ('(microRNA[tiab] OR miRNA[tiab] OR lncRNA[tiab] OR "long non-coding RNA"[tiab] OR '
             '"long noncoding RNA"[tiab] OR circRNA[tiab] OR "circular RNA"[tiab])')
CANCER_QUERIES = {
    "lung": '("lung cancer"[tiab] OR NSCLC[tiab])',
    "liver": '(hepatocellular[tiab] OR "liver cancer"[tiab])',
    "gastric": '("gastric cancer"[tiab] OR "stomach cancer"[tiab])',
    "colorectal": '("colorectal cancer"[tiab] OR "colon cancer"[tiab])',
}


def subtopic_query(names, dp="2010:2026"):
    cancers = " OR ".join(CANCER_QUERIES[n] for n in names)
    return f"{RNA_QUERY} AND ({cancers}) AND {dp}[dp] AND pubmed pmc[sb]"


def ingest_corpus(names, out_dir, notices_csv, n_random=150, n_retracted=100, seed=1, fetcher=None):
    """Sample papers, fetch records and open-access full text, match to Retraction Watch,
    extract citation sentences, and write papers.jsonl and citations.jsonl. Returns a report."""
    import json
    import random
    from collections import Counter
    from pathlib import Path
    from .retraction import NoticeIndex, load_notices, norm_pmid
    from .sources import Fetcher, extract_citation_contexts, fulltext_xml, pubmed_fetch, pubmed_search

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    fetcher = fetcher or Fetcher(out / "cache")
    base = subtopic_query(names)
    all_ids = pubmed_search(fetcher, base)
    ret_ids = pubmed_search(fetcher, base + " AND retracted publication[pt]")
    rng = random.Random(seed)
    sample = sorted(set(rng.sample(all_ids, min(n_random, len(all_ids)))
                        + rng.sample(ret_ids, min(n_retracted, len(ret_ids)))))
    papers = pubmed_fetch(fetcher, sample)
    from .retraction import merge_notices, notices_from_pubmed_links
    notices, _ = load_notices(notices_csv)
    notice_pmids = sorted({pm for p in papers for k, pm in p["links"] if k in ("RetractionIn", "PartialRetractionIn")})
    notice_records = {r["pmid"]: r for r in pubmed_fetch(fetcher, notice_pmids)}
    extra = notices_from_pubmed_links(papers, notice_records)
    notices = merge_notices(notices, extra)
    index = NoticeIndex(notices)
    rep = Counter()
    rep["extra_notices_from_pubmed"] = sum(n.record_id.startswith("PM:") for n in notices)
    rep["corpus_size_pubmed_pmc"], rep["pubmed_retracted_in_query"] = len(all_ids), len(ret_ids)
    cites = []
    # Prefetch open-access full texts in parallel (cached on disk); failures are handled below.
    from concurrent.futures import ThreadPoolExecutor

    def _prefetch(pmcid):
        try:
            return fulltext_xml(fetcher, pmcid)
        except Exception:
            return None
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(_prefetch, [p["pmcid"] for p in papers if p["pmcid"]]))
    for p in papers:
        found, how = index.lookup(p["pmid"], p["doi"])
        p["rw"] = [{"record_id": n.record_id, "status": n.status, "date": str(n.date),
                    "reason_class": n.reason_class} for n in found]
        p["is_notice_record"] = index.is_notice(p["pmid"], p["doi"]) or "Retraction of Publication" in p["pub_types"]
        p["pubmed_retracted"] = "Retracted Publication" in p["pub_types"]
        rw_ret = any(n.status == "retracted" for n in found)
        rep["papers"] += 1
        rep["notice_records"] += p["is_notice_record"]
        rep["rw_matched"] += bool(found)
        rep["rw_retracted"] += rw_ret
        rep["pubmed_flagged_retracted"] += p["pubmed_retracted"]
        rep["both_flag_retracted"] += rw_ret and p["pubmed_retracted"]
        rep["pubmed_only_retracted"] += p["pubmed_retracted"] and not rw_ret
        rep["rw_only_retracted"] += rw_ret and not p["pubmed_retracted"]
        try:
            xml = fulltext_xml(fetcher, p["pmcid"]) if p["pmcid"] else None
        except RuntimeError:        # persistent server error on one document: count it, move on
            xml = None
            rep["fulltext_errors"] += 1
        p["has_fulltext"] = xml is not None
        rep["with_pmcid"] += bool(p["pmcid"])
        rep["with_open_fulltext"] += p["has_fulltext"]
        if xml and not p["is_notice_record"]:
            try:
                contexts = extract_citation_contexts(xml)
            except Exception:       # malformed JATS: count it, move on
                contexts = []
                rep["fulltext_parse_errors"] += 1
            for c in contexts:
                c["citing_pmid"], c["citing_date"] = p["pmid"], p["published"]
                cites.append(c)
    for c in cites:
        pm = norm_pmid(c["cited_pmid"])
        found, _ = index.lookup(pm, c["cited_doi"])
        c["cited_rw_retracted_on"] = next((str(n.date) for n in found if n.status == "retracted" and n.date), "")
        c["cites_after_notice"] = bool(c["cited_rw_retracted_on"] and c["citing_date"] > c["cited_rw_retracted_on"])
    rep["citation_sentences"] = len(cites)
    rep["with_cited_pmid_or_doi"] = sum(bool(c["cited_pmid"] or c["cited_doi"]) for c in cites)
    rep["cites_retracted_paper"] = sum(bool(c["cited_rw_retracted_on"]) for c in cites)
    rep["cites_retracted_after_notice"] = sum(c["cites_after_notice"] for c in cites)
    (out / "papers.jsonl").write_text("\n".join(json.dumps(p) for p in papers), encoding="utf-8")
    (out / "citations.jsonl").write_text("\n".join(json.dumps(c) for c in cites), encoding="utf-8")
    rep["live_http_calls"] = fetcher.live_calls
    (out / "report.json").write_text(json.dumps(dict(rep), indent=1), encoding="utf-8")
    return dict(rep)
