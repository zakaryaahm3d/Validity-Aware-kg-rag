# Tasks

Status: `todo`, `doing`, `review`, `done`. Dates and gates: `docs/PROJECT_GUIDE.md`.

## Blockers (owner)
- [ ] **Network:** my environment cannot reach NCBI, OpenAlex, Semantic Scholar, Crossref, Europe PMC or GitLab (HTTP 403). Allow these hosts in claude.ai under Settings > Capabilities, or run the downloads on your computer.
- [ ] **GitHub:** link your GitHub account to Claude so I can push branches myself. Until then you push the bundle I provide.
- [ ] **Subtopic:** run `python -m vakg subtopics data\retraction_watch.csv` and send me the output.
- [ ] **Reviewer:** recruit one biomedical reviewer.
- [ ] **Model budget:** which model and what spend cap for claim extraction?
- [ ] **Decide on `docs/ideas.md`:** approve or reject I1 to I6.

## Owner tasks
- [ ] Confirm `docs/definitions.md`
- [ ] Hand-check 100 claims (weeks 3-4)
- [ ] Label about 300 claim pairs and the propagation sample (weeks 3-6)
- [ ] Blinded human review (weeks 9-10)
- [ ] Novelty search: early Jan, early Feb, weeks 11-12

## Agent tasks (details in `docs/TASK_SPECS.md`)
| Task | Module | Weeks | Status |
| --- | --- | --- | --- |
| P1 Corpus and labels | `vakg/retraction.py`, `vakg/ingest.py` | 1-2 | doing: Retraction Watch loader, matcher and ledger events done and tested on fixtures; PubMed and citation download blocked |
| P2 Baselines | `vakg/baselines.py` (new) | 1-2 | todo |
| P3 Claim extraction pilot | `vakg/extract.py` | 3-4 | todo |
| P4 Graph and ledger | `vakg/model.py`, `vakg/extract.py` | 3-4 | todo |
| P5 Propagation | `vakg/propagate.py` | 5-6 | todo |
| P6 Answering and abstention | `vakg/retrieve.py` | 5-6 | todo |
| P7 Benchmark and evaluation | `vakg/evaluate.py` | 7-8 | todo |
| P8 Demos | `vakg/extras.py` | 9-10 | todo |
| P9 Reproducibility | whole repo | 11-12 | todo |

## Unverified assumptions (to check on the first real run)
- Retraction Watch date format (`RetractionDate`); unparsed dates are counted by `rwstats`.
- Reason vocabulary: classes in `vakg/retraction.py` use keyword rules; compare with Retraction Watch's list (appendix B) and fix.
- `recorded_at` is set to the notice date, which assumes notices were known when published.
- Subtopic screens match notice titles only, so they undercount.

## Gates (owner ticks)
- [ ] Weeks 1-2: corpus counts reported; B0 and B1 answer 10 questions
- [ ] Weeks 3-4: claim precision at least 0.80; cost fits budget; agreement reported
- [ ] Weeks 5-6: dev set frozen; thresholds tuned on dev only
- [ ] Weeks 7-8: results with confidence intervals; scope freeze Jan 31, 2027
- [ ] Weeks 9-10: reviewer scores collected
- [ ] Weeks 11-12: clean clone reproduces the main table

## Log
- 2026-12-04: repository skeleton created. Toy-data tests only.
- 2026-12-25: P1 part (a) done on branch `p1-retraction-loader`: notice loader, ID normalisation, matching, ledger events, reason classes, `rwstats` and `subtopics` commands, 14 tests. A test caught a regex bug (`circ_` names) and it is fixed. Added `docs/ideas.md`; AGENTS.md and task specs rewritten from the agent's side.
