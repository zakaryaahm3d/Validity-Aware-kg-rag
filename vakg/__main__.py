"""python -m vakg demo
python -m vakg count CSV "term" ...    rough keyword count (title and subject)
python -m vakg subtopics CSV           non-coding RNA retractions split by cancer type
python -m vakg rwstats CSV             what the Retraction Watch file contains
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
elif args in ([], ["demo"]):
    demo()
else:
    print(__doc__)
