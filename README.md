# Validity-Aware KG-RAG for Biomedical Literature

A biomedical literature assistant that tracks whether claims are still valid, answers
with an evidence path, and abstains when evidence is stale.

**Status:** skeleton plus the first part of P1. Retraction Watch loading, matching and
ledger events work and are tested on fixtures. Downloads, extraction, search, answering and
the benchmark are not built yet. See `TASKS.md`.

## Quick start (Python 3.10+, nothing to install)

    python -m vakg demo
    python -m unittest discover -s tests -v
    python -m vakg rwstats data/retraction_watch.csv
    python -m vakg subtopics data/retraction_watch.csv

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
