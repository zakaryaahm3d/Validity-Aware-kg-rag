"""python -m vakg demo
python -m vakg count CSV "term" ...    rough keyword count (title and subject)
python -m vakg subtopics CSV           non-coding RNA retractions split by cancer type
python -m vakg rwstats CSV             what the Retraction Watch file contains
python -m vakg ingest CSV OUT_DIR cancers [n_random n_retracted]
                                       P1 pipeline, e.g. gastric,lung (cached, resumable)
python -m vakg bulk CSV OUT_DIR cancers [limit]
                                       full resumable download (batched, retracted first)
python -m vakg extract OUT_DIR MODEL [n]   P3 pilot with a local Ollama model
python -m vakg sheet OUT_DIR LABEL_DIR     labelling sheet for the reviewer
python -m vakg realrun OUT_DIR RESULTS_DIR   P4-P7 retrieval-level experiment, no model (about 2 minutes)
python -m vakg propproxy OUT_DIR             P5: citation-link flags versus the text-proxy gate
python -m vakg scoresheet SHEET_CSV          proxy gate versus the reviewer's labels
python -m vakg llm OUT_DIR MODEL [n]         P4 relations, P6 answers, P8 sheet (needs Ollama)
python -m vakg timetravel OUT_DIR CSV YYYY-MM-DD
                                       I1: real time-travel candidates for a snapshot date
"""
import sys
from datetime import date
from pathlib import Path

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
elif args[:1] == ["bulk"] and len(args) >= 4:
    from .bulk import run
    run(args[3].split(","), args[2], args[1], int(args[4]) if len(args) > 4 else None)
elif args[:1] == ["extract"] and len(args) >= 3:
    from .extract import ollama_call, run_pilot
    print(run_pilot(Path(args[1]) / "fulltext.jsonl", Path(args[1]) / "p3", ollama_call(args[2]),
                    n=int(args[3]) if len(args) > 3 else 500))
elif args[:1] == ["sheet"] and len(args) == 3:
    from .labelling import propagation_sheet
    print(propagation_sheet(Path(args[1]) / "citations.jsonl", args[2]))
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
elif args[:1] == ["realrun"] and len(args) == 3:
    from .realrun import run as _run
    import json
    rep = _run(args[1], out_dir=args[2])
    print(json.dumps({k: v for k, v in rep.items() if k != "snapshots"}), list(rep["snapshots"]))
elif args[:1] == ["propproxy"] and len(args) == 2:
    from .propreal import summary
    print(summary(Path(args[1]) / "citations.jsonl"))
elif args[:1] == ["scoresheet"] and len(args) == 2:
    from .propreal import score_sheet
    print(score_sheet(args[1]))
elif args[:1] == ["llm"] and len(args) in (3, 4):
    from . import realrun as R
    from .extract import ollama_call
    from .llmrun import answer_questions, blind_sheet, label_dependence, relate_pairs, score_answers
    import json
    n, call = (int(args[3]) if len(args) > 3 else 50), ollama_call(args[2])
    out = Path(args[1])
    papers, ft = R.load(out)
    g, by_paper = R.build_graph(papers, ft)
    idx = R.Index(g)
    T = date(2023, 1, 1)
    cand = [c for c in R.candidates(papers, by_paper, T) if R.split_by_paper(c["pmid"]) == "test"][:n]
    ctrl = R.controls(papers, by_paper, T, n)
    from .benchmark import as_of_pair
    qs = []
    for i, c in enumerate(cand):
        b, a = as_of_pair(c["notice"], T)
        qs.append({"id": f"r{c['pmid']}", "kind": "retracted_later", "title": c["title"], "before": b, "after": a})
    for i, c in enumerate(ctrl):
        b, a = as_of_pair(cand[i % len(cand)]["notice"], T) if cand else (T, T)
        qs.append({"id": f"o{c['pmid']}", "kind": "ordinary", "title": c["title"], "before": b, "after": a})
    (out / "p6").mkdir(exist_ok=True)
    relate_pairs(g, idx, call, out / "p6" / "relations.jsonl", n=n)
    answer_questions(g, idx, qs, call, out / "p6" / "answers.jsonl")
    print(json.dumps(score_answers(g, out / "p6" / "answers.jsonl"), indent=1))
    print(blind_sheet(out / "p6" / "answers.jsonl", out / "p6"))
elif args in ([], ["demo"]):
    demo()
else:
    print(__doc__)
