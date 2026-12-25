# Tasks

Status: `todo`, `doing`, `review`, `done`. Dates and gates: `docs/PROJECT_GUIDE.md`.

## Decisions made by the owner (2026-12-25)
- [x] GitHub App installed; branch pushed; `p1-retraction-loader` merged into `main` (owner approved).
- [x] **Subtopic:** non-coding RNA in lung, liver, gastric and colorectal cancer, 2010 to 2026, in PubMed Central (18,137 unique papers).
- [x] **Claim extraction (P3):** open model on the owner's own GPU via Ollama. The agent writes and tests the script; the owner runs it and returns `p3/stats.json` and `p3/check_sample.csv`.
- [x] **Full download:** started by the agent in the background (resumable). Data lives in the agent's temporary environment, not in the repo; to keep it, run `python -m vakg bulk` on your own computer.
- [x] **Reviewer:** the owner has one. Sheet 1 is ready (`labelling/`); guide in `docs/annotation_guide.md`.
- [ ] **Retraction ground truth:** Retraction Watch alone missed 19% of PubMed-flagged retractions, so the agent uses Retraction Watch plus PubMed links. Crossref is not yet added. Confirm.
- [ ] **Repository is public:** the plan and these files are visible to anyone. Make it private if you worry about being scooped. Never commit the `*_DO_NOT_SHARE.csv` key files (ignored already).

## Owner tasks
- [ ] Confirm `docs/definitions.md`
- [ ] Hand-check 100 claims (weeks 3-4)
- [ ] Label about 300 claim pairs and the propagation sample (weeks 3-6)
- [ ] Blinded human review (weeks 9-10)
- [ ] Novelty search: early Jan, early Feb, weeks 11-12

## Agent tasks (details in `docs/TASK_SPECS.md`)
| Task | Module | Weeks | Status |
| --- | --- | --- | --- |
| P1 Corpus and labels | `vakg/retraction.py`, `vakg/sources.py`, `vakg/ingest.py`, `vakg/bulk.py` | 1-2 | review: full download done, 18,013 papers, 866k citation sentences, 738 retracted (`docs/p1_full_report.md`) |
| P2 Baselines | `vakg/baselines.py` (new) | 1-2 | todo |
| P3 Claim extraction pilot | `vakg/extract.py` | 3-4 | script written and tested with a fake model; waits for the owner to run it on a local GPU |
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
- 2026-12-25 (evening): owner decisions recorded above. Merged `p1-retraction-loader` into `main`. New branch `p1b-bulk-download`: batched NCBI full-text download (20 papers per call, about 1 second), `vakg/bulk.py` (resumable, retracted first), `vakg/extract.py` (local-model claim extraction with exact-sentence check), `vakg/labelling.py` and `docs/annotation_guide.md`. Citation IDs now cover 99.6% of sentences in a 40-paper smoke test (NCBI reference lists), versus 47% from Europe PMC. Fixed: sentence splitter before lowercase gene names; restart-safe resume.
- 2026-12-25 (05:20): full download finished (numbers in `docs/p1_full_report.md`). Fixed a crash on a bad PMC id (one bad id no longer stops a batch) and sped up claim lookups. Reviewer Sheet 1 regenerated from the full data. Model for P3: see PROJECT notes, owner runs it. Branch `p1b-bulk-download` NOT merged; waiting for owner.
- 2026-12-26: P4 to P7 run on the real corpus without a model: `docs/p4_p7_report.md` (rule-based claims 81,895; ledger 4,331 events; plain retrieval puts retracted claims in 28% of slots on questions about later-retracted papers and 4-5% on ordinary questions; validity-aware filter removes them with no loss before the notice). Propagation: 4,397 papers flagged by citation link vs 1,166 by a text-proxy gate. New: `vakg/rules.py`, `realrun.py`, `propreal.py`, `llmrun.py`, `prompts/plain_answer.txt`, `docs/related_work.md` (closest work: arXiv 2610.17719), `docs/paper_draft.md`. Needs owner: reviewer labels (Sheet 1), `python -m vakg llm` on the GPU, hand check of claims. Branch `p4-p9-realrun`; not merged.
