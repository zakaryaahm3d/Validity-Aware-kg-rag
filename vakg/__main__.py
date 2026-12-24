"""python -m vakg demo
python -m vakg count CSV "term" ...    rough keyword count (title and subject)
python -m vakg subtopics CSV           non-coding RNA retractions split by cancer type
python -m vakg rwstats CSV             what the Retraction Watch file contains
python -m vakg ingest CSV OUT_DIR cancers [n_random n_retracted]
                                       P1 pipeline, e.g. gastric,lung (cached, resumable)
python -m vakg timetravel OUT_DIR CSV YYYY-MM-DD
                                       I1: real time-travel candidates for a snapshot date
"""
import sys
from datetime import date

from .ingest import count_cross, count_subtopics
from .propagate import propagate
from .retrieve import retrieve
from .retraction import load_notices
from .toy import toy_graph


def demo():
    g, now = toy_graph(), date(2025, 1, 1)
    print("propagated:", propagate(g, now))
    for key, value in retrieve(g, "does drug x reduce tumour growth", now).items():
        print(f"{key}: {value}")


def rwstats(path):
    notices, stats = load_notices(path)
    for k in sorted(stats):
        print(f"{k}: {stats[k]}")
    dates = [n.date for n in notices if n.date]
    if dates:
        print(f"notice dates: {min(dates)} to {max(dates)}")


args = sys.argv[1:]
if args[:1] == ["count"] and len(args) > 2:
    for kw, (total, ok) in count_subtopics(args[1], args[2:]).items():
        print(f"{kw}: {total} retractions, {ok} with PMID or DOI")
elif args[:1] == ["subtopics"] and len(args) == 2:
    print("group: retractions with an ID (of which finding-level reasons)")
    for name, (n, bad) in sorted(count_cross(args[1]).items(), key=lambda kv: -kv[1][0]):
        print(f"{name}: {n} ({bad})")
elif args[:1] == ["rwstats"] and len(args) == 2:
    rwstats(args[1])
elif args[:1] == ["ingest"] and len(args) >= 4:
    import json
    from .ingest import ingest_corpus
    nr, nt = (int(args[4]), int(args[5])) if len(args) >= 6 else (150, 100)
    print(json.dumps(ingest_corpus(args[3].split(","), args[2], args[1], nr, nt), indent=1))
elif args[:1] == ["timetravel"] and len(args) == 4:
    import json
    from collections import Counter
    from pathlib import Path

    from .benchmark import time_travel_candidates
    from .retraction import NoticeIndex, load_notices
    out = Path(args[1])
    papers = [json.loads(line) for line in (out / "papers.jsonl").read_text(encoding="utf-8").splitlines()]
    index = NoticeIndex(load_notices(args[2])[0])
    found = time_travel_candidates(papers, index, date.fromisoformat(args[3]))
    print(len(found), "candidates (Retraction Watch only); by reason class:",
          dict(Counter(c["reason_class"] for c in found)))
elif args in ([], ["demo"]):
    demo()
else:
    print(__doc__)
