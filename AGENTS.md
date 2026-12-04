# Instructions for AI agents

## Read first
1. `TASKS.md`: what is done and what is next
2. `docs/PROJECT_GUIDE.md`: current method, timeline and gates
3. `docs/definitions.md`: status and relation meanings
4. `docs/plan/project_plan.md`: original plan (background). Where it differs from
   the guide, tell the owner; the guide lists the proposed changes.

## Commands
- Test: `python -m unittest discover -s tests -v`
- Demo: `python -m vakg demo`

## Rules
- Work on one task at a time, on its own branch. Propose a short plan first.
- Keep the data model and status rules in `vakg/model.py`. Ask before changing them.
- Put code in the matching module. Add files or dependencies only when needed,
  and list new dependencies in `requirements.txt` with pinned versions.
- Replace `NotImplementedError` stubs; keep the tests passing.
- Add a test for every status or propagation rule.
- Never invent data, results, citations or API fields. If a source or field is not
  what you expected, stop and ask.
- Log model name, prompt version, data snapshot (commit or date) and seed per run.
- Never tune on the test set. Never use information dated after a question's `as_of`.
- Cache downloads and model outputs. Report estimated cost before any run over 500 papers.
- Never commit data, model outputs containing full text, or API keys.

## After every task
- Update `TASKS.md`: status, and one log line with date, what changed and what is untested.
- Update `README.md` if commands or layout changed.
- Tell the owner what works, what is untested and what to check by hand.
- Do not mark a gate as passed; only the owner does that.
