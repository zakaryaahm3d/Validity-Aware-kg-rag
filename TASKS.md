# Tasks

Status: `todo`, `doing`, `review`, `done`. Dates and gates: `docs/PROJECT_GUIDE.md`.

## Blockers and decisions (owner)
- [x] Network hosts allowed (checked 2026-12-25: NCBI, Europe PMC, OpenAlex, Crossref reachable; GitLab and Semantic Scholar rate-limit).
- [ ] **GitHub push:** the Claude GitHub App is not installed for the repo, so I cannot push. Install it at https://github.com/apps/claude/installations/select_target or reconnect GitHub in claude.ai settings. Until then, use the bundle.
- [ ] **Subtopic (provisional):** non-coding RNA in lung, liver, gastric and colorectal cancer (about 19k papers in PMC, about 770 retracted). Confirm or change. See `docs/p1_pilot_report.md`.
- [ ] **Reviewer:** recruit one biomedical reviewer.
- [ ] **Model and budget for claim extraction (P3):** which model, what spend cap? I have no model API key in this environment.
- [ ] **Retraction ground truth:** the plan treats Retraction Watch as ground truth, but it missed 19% of PubMed-flagged retractions. Approve using Retraction Watch plus PubMed links (done) plus Crossref (not yet).

## Owner tasks
- [ ] Confirm `docs/definitions.md`
- [ ] Hand-check 100 claims (weeks 3-4)
- [ ] Label about 300 claim pairs and the propagation sample (weeks 3-6)
- [ ] Blinded human review (weeks 9-10)
- [ ] Novelty search: early Jan, early Feb, weeks 11-12

## Agent tasks (details in `docs/TASK_SPECS.md`)
| Task | Module | Weeks | Status |
| --- | --- | --- | --- |
| P1 Corpus and labels | `vakg/retraction.py`, `vakg/sources.py`, `vakg/ingest.py` | 1-2 | review: pipeline works on real data (245-paper pilot, `docs/p1_pilot_report.md`); full 19k download not run yet |
| P2 Baselines | `vakg/baselines.py` (new) | 1-2 | todo |
| P3 Claim extraction pilot | `vakg/extract.py` | 3-4 | todo |
| P4 Graph and ledger | `vakg/model.py`, `vakg/extract.py` | 3-4 | todo |
| P5 Propagation | `vakg/propagate.py` | 5-6 | todo |
| P6 Answering and abstention | `vakg/retrieve.py` | 5-6 | todo |
| P7 Benchmark and evaluation | `vakg/evaluate.py` | 7-8 | todo |
| P8 Demos | `vakg/extras.py` | 9-10 | todo |
| P9 Reproducibility | whole repo | 11-12 | todo |

## Assumptions and what is checked
- Checked on the real file: date format parses (0 failures in 74,926 rows); 112 reason terms reviewed, keyword rules look sensible.
- Not checked: reason rules against Retraction Watch's official list (appendix B).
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
- 2026-12-25 (later): network opened. Real pilot on 245 gastric papers: parsers and matcher work. Found Retraction Watch misses 19% of PubMed-flagged retractions, so added PubMed links as a second source. Implemented I1 to I6 (`vakg/benchmark.py`, `status_intervals`, `retracted_admin`, `cite_link_flags`, poisoning and flip metrics), 25 tests. Fixed: Europe PMC server errors no longer crash a run; failures are cached. Severity order changed so `retracted_admin` outranks `contested`.
