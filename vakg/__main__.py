"""python -m vakg demo
python -m vakg count retraction_watch.csv "keyword1" "keyword2"
"""
import sys
from datetime import date

from .ingest import count_subtopics
from .propagate import propagate
from .retrieve import retrieve
from .toy import toy_graph


def demo():
    g, now = toy_graph(), date(2025, 1, 1)
    print("propagated:", propagate(g, now))
    for key, value in retrieve(g, "does drug x reduce tumour growth", now).items():
        print(f"{key}: {value}")


if sys.argv[1:2] == ["count"] and len(sys.argv) > 3:
    for kw, (total, ok) in count_subtopics(sys.argv[2], sys.argv[3:]).items():
        print(f"{kw}: {total} retractions, {ok} with PMID or DOI")
elif sys.argv[1:] in ([], ["demo"]):
    demo()
else:
    print(__doc__)
