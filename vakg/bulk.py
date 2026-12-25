"""P1 at full scale: resumable, staged download. Each stage skips work already on disk.

Stages (files in OUT_DIR):
  1 ids.json          PMIDs per year slice (retracted first), so partial runs are still useful
  2 records.jsonl     PubMed records
  3 fulltext.jsonl    compact full text (abstract, results/discussion, citation sentences)
  4 papers.jsonl, citations.jsonl, report.json   matching to retraction notices
Run it again after any interruption; it continues where it stopped.
"""
import json
import time
from collections import Counter
from pathlib import Path

from .ingest import subtopic_query
from .retraction import (NoticeIndex, load_notices, merge_notices, norm_pmid,
                         notices_from_pubmed_links)
from .sources import Fetcher, pmc_fulltext_batch, pubmed_fetch, pubmed_search

YEARS = range(2010, 2027)


def _log(out, msg):
    line = time.strftime("%H:%M:%S ") + msg
    print(line, flush=True)
    with open(out / "progress.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def _lines(path):
    """JSON lines from a file; a half-written last line (after a crash) is ignored."""
    out = []
    for x in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
        try:
            out.append(json.loads(x))
        except ValueError:
            continue
    return out


def run(names, out_dir, notices_csv, limit=None, fetcher=None):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    f = fetcher or Fetcher(out / "cache", min_interval=0.5)

    # stage 1: ids
    ids_path = out / "ids.json"
    if not ids_path.exists():
        retracted, rest = [], []
        for y in YEARS:
            base = subtopic_query(names, dp=str(y))
            r = pubmed_search(f, base + " AND retracted publication[pt]")
            a = pubmed_search(f, base)
            retracted += r
            rest += [x for x in a if x not in set(r)]
            _log(out, f"ids {y}: {len(a)} papers, {len(r)} retracted")
        ids_path.write_text(json.dumps({"retracted": retracted, "rest": rest}), encoding="utf-8")
    ids = json.loads(ids_path.read_text(encoding="utf-8"))
    order = list(dict.fromkeys(ids["retracted"] + ids["rest"]))   # a paper can fall in two year slices
    if limit:
        order = ids["retracted"][:limit // 4] + ids["rest"][:limit - limit // 4]

    # stage 2: PubMed records
    rec_path = out / "records.jsonl"
    have = {r["pmid"] for r in _lines(rec_path)}
    todo = [x for x in order if x not in have]
    with open(rec_path, "a", encoding="utf-8") as fh:
        for i in range(0, len(todo), 200):
            for r in pubmed_fetch(f, todo[i:i + 200]):
                fh.write(json.dumps(r) + "\n")
            fh.flush()
            if (i // 200) % 10 == 0:
                _log(out, f"records {len(have) + min(i + 200, len(todo))}/{len(have) + len(todo)}")
    records = {r["pmid"]: r for r in _lines(rec_path)}

    # stage 3: compact full text, 20 per call
    ft_path = out / "fulltext.jsonl"
    done = {r["pmcid"] for r in _lines(ft_path)}
    tried_path = out / "fulltext_tried.txt"
    tried = set(tried_path.read_text().split()) if tried_path.exists() else set()
    want = [records[p]["pmcid"] for p in order if p in records and records[p]["pmcid"]]
    todo = [x for x in want if x not in done and x not in tried]
    with open(ft_path, "a", encoding="utf-8") as fh, open(tried_path, "a") as th:
        for i in range(0, len(todo), 20):
            chunk = todo[i:i + 20]
            for pid, rec in pmc_fulltext_batch(f, chunk).items():
                fh.write(json.dumps({"pmcid": pid, **rec}) + "\n")
            fh.flush()
            th.write("\n".join(chunk) + "\n")
            th.flush()
            if (i // 20) % 25 == 0:
                _log(out, f"fulltext {len(done) + len(tried) + i}/{len(want)} requested")
    fulltext = {r["pmcid"]: r for r in _lines(ft_path)}

    # stage 4: match to retraction notices, resolve citations
    notices, _ = load_notices(notices_csv)
    papers = [records[p] for p in order if p in records]
    link_ids = sorted({pm for p in papers for k, pm in p["links"] if k in ("RetractionIn", "PartialRetractionIn")})
    notice_records = {r["pmid"]: r for r in pubmed_fetch(f, link_ids)} if link_ids else {}
    index = NoticeIndex(merge_notices(notices, notices_from_pubmed_links(papers, notice_records)))
    rep, cites = Counter(), []
    for p in papers:
        found, _ = index.lookup(p["pmid"], p["doi"])
        p["rw"] = [{"record_id": n.record_id, "status": n.status, "date": str(n.date),
                    "reason_class": n.reason_class} for n in found]
        p["is_notice_record"] = index.is_notice(p["pmid"], p["doi"]) or "Retraction of Publication" in p["pub_types"]
        p["pubmed_retracted"] = "Retracted Publication" in p["pub_types"]
        ft = fulltext.get(p["pmcid"])
        p["has_fulltext"] = ft is not None
        retracted = any(n["status"] == "retracted" for n in p["rw"])
        rep["papers"] += 1
        rep["notice_records"] += p["is_notice_record"]
        rep["retracted_any_source"] += retracted
        rep["pubmed_flagged"] += p["pubmed_retracted"]
        rep["with_fulltext"] += p["has_fulltext"]
        if ft and not p["is_notice_record"]:
            for c in ft["contexts"]:
                found, _ = index.lookup(norm_pmid(c["cited_pmid"]), c["cited_doi"])
                on = next((str(n.date) for n in found if n.status == "retracted" and n.date), "")
                cites.append({**c, "citing_pmid": p["pmid"], "citing_date": p["published"],
                              "cited_rw_retracted_on": on,
                              "cites_after_notice": bool(on and p["published"] > on)})
    rep["citation_sentences"] = len(cites)
    rep["with_cited_id"] = sum(bool(c["cited_pmid"] or c["cited_doi"]) for c in cites)
    rep["cites_retracted_paper"] = sum(bool(c["cited_rw_retracted_on"]) for c in cites)
    rep["cites_after_notice"] = sum(c["cites_after_notice"] for c in cites)
    (out / "papers.jsonl").write_text("\n".join(json.dumps(p) for p in papers), encoding="utf-8")
    (out / "citations.jsonl").write_text("\n".join(json.dumps(c) for c in cites), encoding="utf-8")
    (out / "report.json").write_text(json.dumps(dict(rep), indent=1), encoding="utf-8")
    _log(out, "done " + json.dumps(dict(rep)))
    return dict(rep)
