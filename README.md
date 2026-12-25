# Validity-Aware KG-RAG for Biomedical Literature

A biomedical literature assistant that tracks whether claims are still valid, answers
with an evidence path, and abstains when evidence is stale.

**Status:** P1 pipeline runs on real data (see `docs/p1_pilot_report.md`) and ideas I1 to I6 are in code with tests.
Claim extraction, search, answering and the benchmark runner still need a model and budget. See `TASKS.md`.

## Quick start (Python 3.10+, nothing to install)

    python -m vakg demo
    python -m unittest discover -s tests -v
    python -m vakg rwstats data/retraction_watch.csv
    python -m vakg subtopics data/retraction_watch.csv
    python -m vakg ingest data/retraction_watch.csv data/pilot gastric 150 100   # needs internet; resumable
    python -m vakg timetravel data/pilot data/retraction_watch.csv 2024-01-01
    python -m vakg bulk data/retraction_watch.csv data/full lung,liver,gastric,colorectal   # full corpus, resumable
    python -m vakg extract data/full llama3.1:8b 500      # P3 on your GPU; needs Ollama and a pulled model
    python -m vakg sheet data/full labelling              # reviewer sheet
    python -m vakg realrun data/full results              # P4-P7 without a model (about 2 min, needs scikit-learn)
    python -m vakg propproxy data/full                    # P5 citation-link vs proxy gate
    python -m vakg scoresheet labelling/propagation_sheet.csv   # after the reviewer fills the labels
    python -m vakg llm data/full qwen2.5:7b-instruct 50   # P4 relations, P6 answers, P8 blinded sheet (Ollama)

Get the CSV: <https://gitlab.com/crossref/retraction-watch-data/-/raw/main/retraction_watch.csv?ref_type=heads&inline=false>

## Layout

| Path | Contents |
| --- | --- |
| `AGENTS.md` | How the AI agent works here |
| `TASKS.md` | Blockers, tasks, gates, log |
| `docs/PROJECT_GUIDE.md` | Method, timeline, gates, experiments |
| `docs/TASK_SPECS.md` | What the agent does in each task and how it checks |
| `docs/ideas.md` | Proposals waiting for approval |
| `docs/definitions.md` | Statuses, relations, assumptions |
| `docs/plan/` | Original project plan |
| `vakg/` | Code |
| `prompts/` | Prompts used by models inside the system |
| `tests/` | Tests (also run by GitHub Actions) |
| `data/`, `results/` | Downloads and run outputs (not committed) |

## Working with the agent

Say "do P1" (or the next task). The agent works on a branch, checks its own work,
reports in a few lines, and asks you before anything is merged into `main`.
