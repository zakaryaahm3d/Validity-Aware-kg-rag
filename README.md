# Validity-Aware KG-RAG for Biomedical Literature

A biomedical literature assistant that tracks whether claims are still valid,
answers with an evidence path, and abstains when evidence is stale.

**Status:** skeleton. Core status logic runs on toy data. Ingestion, extraction,
vector search, answering and the benchmark are not built yet (see `TASKS.md`).

## Quick start (Python 3.10+, nothing to install)

    python -m vakg demo
    python -m unittest discover -s tests -v

## Layout

| Path | Contents |
| --- | --- |
| `AGENTS.md` | Standing rules for the AI agent |
| `TASKS.md` | Progress tracker the agent updates |
| `docs/PROJECT_GUIDE.md` | Steps, timeline, gates, experiments |
| `docs/AGENT_PROMPTS.md` | One prompt per task |
| `docs/definitions.md` | Meaning of each status and relation |
| `docs/plan/` | Original project plan |
| `vakg/` | Code |
| `prompts/` | Prompts used by models inside the system |
| `tests/` | Tests, also run by GitHub Actions |
| `data/`, `results/` | Downloads and run outputs (not committed) |

## Working with the agent

1. Connect your coding agent to this repository.
2. Tell it: `Read AGENTS.md and TASKS.md, then do task P1 from docs/AGENT_PROMPTS.md.`
3. Review its changes, check the gate in `TASKS.md`, merge, and move on.
