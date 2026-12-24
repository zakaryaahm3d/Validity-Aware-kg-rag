"""P7: benchmark builder. I1 time-travel questions and I6 as-of flip pairs.

I1: freeze the system at snapshot date T. A question is real if the paper it relies on was
published by T and a retraction notice is dated after T. No retractions are injected.
Caveat: a language model may already know a retraction from pre-training, so every
question also needs a no-retrieval control run (see evaluate.poisoning_rate).
"""
import hashlib
from dataclasses import dataclass, field
from datetime import date, timedelta


@dataclass
class Question:
    id: str
    text: str
    as_of_before: date
    as_of_after: date
    paper_ids: list
    support_claims: list = field(default_factory=list)
    gold_before: str = ""
    gold_after: str = ""
    kind: str = "real_time_travel"      # or "injected" or "ordinary"
    reason_class: str = ""
    split: str = ""


def time_travel_candidates(papers, index, snapshot):
    """Papers published on or before `snapshot` with a retraction notice dated after it.

    papers: dicts with pmid, doi, published (YYYY-MM-DD). Returns one dict per paper.
    """
    out = []
    for p in papers:
        if not p.get("published") or date.fromisoformat(p["published"]) > snapshot:
            continue
        notices, _ = index.lookup(p.get("pmid"), p.get("doi"))
        later = [n for n in notices if n.status == "retracted" and n.date and n.date > snapshot]
        if later and not index.is_notice(p.get("pmid"), p.get("doi")):
            n = later[0]
            out.append({"pmid": p["pmid"], "doi": p.get("doi", ""), "published": p["published"],
                        "notice_date": str(n.date), "reason_class": n.reason_class,
                        "record_id": n.record_id})
    return out


def split_by_paper(paper_id, seed="vakg", dev_share=0.3):
    """Deterministic dev/test split by retracted paper, so one retraction never sits in both."""
    h = int(hashlib.sha256(f"{seed}:{paper_id}".encode()).hexdigest(), 16) % 1000
    return "dev" if h < dev_share * 1000 else "test"


def as_of_pair(notice_date, snapshot, margin_days=30):
    """I6: one date before and one after the notice. The 'before' date never precedes the snapshot."""
    before = max(snapshot, notice_date - timedelta(days=margin_days))
    return before, notice_date + timedelta(days=margin_days)
