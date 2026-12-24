"""P1: Retraction Watch loading, ID normalisation, matching, ledger events.

Column names follow the Crossref documentation. The date format and the reason
vocabulary are NOT yet checked against the real file; load_notices counts anything
it cannot parse so the first real run shows the gaps.
"""
import csv
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime

MISSING = {"", "0", "unavailable", "none", "n/a", "na"}
NATURE = {"retraction": "retracted", "correction": "corrected",
          "expression of concern": "concern", "reinstatement": "reinstated"}
DATE_FORMATS = ("%m/%d/%Y %H:%M", "%m/%d/%Y", "%Y-%m-%d", "%Y-%m-%d %H:%M:%S")

# A retraction is not always a statement that the findings are false.
UNRELIABLE = ("fabricat", "falsif", "manipulat", "image", "about data", "about results",
              "error in data", "error in results", "error in analyses", "error in methods",
              "not reproducible", "unreliable", "contaminat", "paper mill", "misconduct")
ADMINISTRATIVE = ("duplication", "plagiarism", "authorship", "copyright", "legal",
                  "error by journal", "error by publisher")


def norm_doi(value):
    v = (value or "").strip().lower()
    if v in MISSING:
        return None
    v = re.sub(r"^(https?://)?(dx\.)?doi\.org/", "", v).removeprefix("doi:").strip()
    return v if v.startswith("10.") else None


def norm_pmid(value):
    v = (value or "").strip()
    return str(int(v)) if v.isdigit() and int(v) > 0 else None


def parse_date(value):
    v = (value or "").strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(v, fmt).date()
        except ValueError:
            pass
    return None


def reason_class(reasons):
    """unreliable (any finding-level reason), administrative (only non-finding reasons), else unclear."""
    kinds = []
    for r in reasons:
        r = r.lower()
        kinds.append("unreliable" if any(k in r for k in UNRELIABLE)
                     else "administrative" if any(k in r for k in ADMINISTRATIVE) else "unclear")
    if "unreliable" in kinds:
        return "unreliable"
    return "administrative" if kinds and all(k == "administrative" for k in kinds) else "unclear"


@dataclass(frozen=True)
class Notice:
    record_id: str
    nature: str          # as in the file
    status: str          # ledger status: retracted, corrected, concern, reinstated
    date: object         # datetime.date or None
    orig_doi: object
    orig_pmid: object
    notice_doi: object
    notice_pmid: object
    reasons: tuple
    reason_class: str
    title: str


def load_notices(path):
    notices, stats = [], Counter()
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        for row in csv.DictReader(f):
            stats["rows"] += 1
            status = NATURE.get((row.get("RetractionNature") or "").strip().lower())
            if status is None:
                stats["unknown_nature"] += 1
                continue
            reasons = tuple(r.strip().lstrip("+").strip()
                            for r in (row.get("Reason") or "").split(";") if r.strip())
            n = Notice(
                record_id=(row.get("Record ID") or "").strip(),
                nature=(row.get("RetractionNature") or "").strip(), status=status,
                date=parse_date(row.get("RetractionDate")),
                orig_doi=norm_doi(row.get("OriginalPaperDOI")),
                orig_pmid=norm_pmid(row.get("OriginalPaperPubMedID")),
                notice_doi=norm_doi(row.get("RetractionDOI")),
                notice_pmid=norm_pmid(row.get("RetractionPubMedID")),
                reasons=reasons, reason_class=reason_class(reasons),
                title=(row.get("Title") or "").strip())
            stats["bad_date"] += n.date is None
            stats["no_original_id"] += not (n.orig_doi or n.orig_pmid)
            stats[f"status:{status}"] += 1
            stats[f"reason_class:{n.reason_class}"] += status == "retracted"
            notices.append(n)
    return notices, stats


class NoticeIndex:
    def __init__(self, notices):
        self.by_pmid, self.by_doi = defaultdict(list), defaultdict(list)
        self.notice_ids = set()
        for n in notices:
            if n.orig_pmid:
                self.by_pmid[n.orig_pmid].append(n)
            if n.orig_doi:
                self.by_doi[n.orig_doi].append(n)
            if n.notice_pmid:
                self.notice_ids.add(("pmid", n.notice_pmid))
            if n.notice_doi:
                self.notice_ids.add(("doi", n.notice_doi))

    def lookup(self, pmid=None, doi=None):
        """Return (notices sorted by date, method). Method is pmid, doi, pmid+doi or None."""
        pmid, doi = norm_pmid(pmid), norm_doi(doi)
        by_p = set(self.by_pmid.get(pmid, ())) if pmid else set()
        by_d = set(self.by_doi.get(doi, ())) if doi else set()
        method = "+".join(m for m, s in (("pmid", by_p), ("doi", by_d)) if s) or None
        found = sorted(by_p | by_d, key=lambda n: (n.date is None, n.date, n.record_id))
        return found, method

    def is_notice(self, pmid=None, doi=None):
        """True if this record is itself a retraction notice and must not be used as evidence."""
        return (("pmid", norm_pmid(pmid)) in self.notice_ids
                or ("doi", norm_doi(doi)) in self.notice_ids)


def apply_notices(graph, papers, index):
    """papers: {paper_id: {"pmid": ..., "doi": ...}}.

    Paper-level notices are applied to every claim of the paper (known simplification,
    see docs/definitions.md). recorded_at is the notice date: we assume the notice was
    known when published. Undated notices are skipped and counted.
    """
    report = Counter()
    claims_by_paper = defaultdict(list)
    for c in graph.claims.values():
        claims_by_paper[c.paper_id].append(c.id)
    for pid, ids in papers.items():
        if index.is_notice(ids.get("pmid"), ids.get("doi")):
            report["notice_record_in_corpus"] += 1
            continue
        notices, method = index.lookup(ids.get("pmid"), ids.get("doi"))
        if not notices:
            report["unmatched_papers"] += 1
            continue
        report[f"matched_by:{method}"] += 1
        for n in notices:
            if n.date is None:
                report["undated_notice_skipped"] += 1
                continue
            for cid in claims_by_paper.get(pid, ()):
                graph.record(cid, n.status, n.date,
                             f"RW:{n.record_id} {n.nature} [{n.reason_class}]", recorded_at=n.date)
                report[f"events:{n.status}"] += 1
    return report
