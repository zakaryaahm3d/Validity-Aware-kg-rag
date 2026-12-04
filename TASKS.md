# Tasks

Status: `todo`, `doing`, `review`, `done`. Dates and details: `docs/PROJECT_GUIDE.md`.

## Owner (human)
- [ ] Choose subtopic: ______
- [ ] Recruit biomedical reviewer
- [ ] Confirm status and relation definitions in `docs/definitions.md`
- [ ] Hand-check 100 claims (weeks 3-4)
- [ ] Label about 300 claim pairs and the propagation sample (weeks 3-6)
- [ ] Blinded human review (weeks 9-10)
- [ ] Novelty search: early Jan, early Feb, weeks 11-12

## Agent
| Task | Module | Weeks | Status |
| --- | --- | --- | --- |
| P1 Corpus and labels | `vakg/ingest.py` | 1-2 | todo |
| P2 Baselines | `vakg/baselines.py` (new) | 1-2 | todo |
| P3 Claim extraction pilot | `vakg/extract.py` | 3-4 | todo |
| P4 Graph and ledger | `vakg/model.py`, `vakg/extract.py` | 3-4 | todo |
| P5 Propagation | `vakg/propagate.py` | 5-6 | todo |
| P6 Answering and abstention | `vakg/retrieve.py` | 5-6 | todo |
| P7 Benchmark and evaluation | `vakg/evaluate.py` | 7-8 | todo |
| P8 Demos | `vakg/extras.py` | 9-10 | todo |
| P9 Reproducibility | whole repo | 11-12 | todo |

## Gates (owner ticks)
- [ ] Weeks 1-2: corpus counts reported; B0 and B1 answer 10 questions
- [ ] Weeks 3-4: claim precision at least 0.80; cost fits budget; agreement reported
- [ ] Weeks 5-6: dev set frozen; thresholds tuned on dev only
- [ ] Weeks 7-8: results with confidence intervals; scope freeze Jan 31, 2027
- [ ] Weeks 9-10: reviewer scores collected
- [ ] Weeks 11-12: clean clone reproduces the main table

## Log
- 2026-12-04: repository skeleton created. Only toy-data tests have run.
