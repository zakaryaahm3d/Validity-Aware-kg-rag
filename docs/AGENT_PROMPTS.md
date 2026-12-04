# Coding Agent Prompts

The agent reads `AGENTS.md` for its standing rules. To run a task, tell it:

```
Read AGENTS.md and TASKS.md, then do task P1 from docs/AGENT_PROMPTS.md.
```

Replace P1 with the next open task. Fill in any <PLACEHOLDER> first.
Prompts used inside the system are in `prompts/`.

### P1: Corpus and labels (weeks 1–2)

```
Subtopic query: <PUBMED QUERY>. Build ingestion that:
1. Downloads PubMed records and PMC open-access full text through official NCBI
   services, within their rate limits, keeping licence information.
2. Loads the Retraction Watch CSV and matches by PMID, then DOI. Treat blank,
   "unavailable" and 0 as missing. Keep unmatched rows in a report.
3. Keeps notice date and nature (Retraction, Correction, Expression of concern,
   Reinstatement) as separate events.
4. Pulls citation edges from Semantic Scholar or OpenAlex, with citation context
   sentences where available. Do not use OpenAlex's retraction flag as truth.
Report: papers, share with full text, events by type, match failures, citation
edges, share of edges with context.
```

### P2: Baselines (weeks 1–2)

```
Build B0: chunk, embed, FAISS, answer with citations. Build B1: B0 plus removal
of papers whose Retraction Watch status is retracted as of the question date.
Same model, chunks and k for both. Then add LightRAG and PaperQA2 using their own
repositories, and record versions and settings.
```

### P3: Claim extraction pilot (weeks 3–4)

```
Using prompts/claim_extraction.txt, extract claims from 500 papers. Require
each source sentence to match the paper text exactly; reject and count failures.
Output a random sample of 100 claims as CSV with blank columns "correct" and
"error_type". Report tokens, time and projected cost for the full corpus. Stop there.
```

### P4: Graph and status ledger (weeks 3–4)

```
Extend the graph in vakg/model.py (NetworkX only if needed), plus a FAISS index over claims.
Generate candidate claim pairs by embedding similarity and shared PubTator
entities, then label them with prompts/claim_relation.txt. The ledger is append-only, with
valid_from and recorded_at. status(claim, as_of) must be reproducible for any past
date. A reinstatement must undo a retraction in a test.
```

### P5: Propagation (weeks 5–6)

```
For each retracted or superseded paper, find citing claims and label each citation
with prompts/citation_dependency.txt. Mark dependent claims at_risk only, with a score and the path that
caused it. Make threshold and maximum hops configurable (start with 1 hop).
Export a sample of flagged AND unflagged citing claims for hand labelling.
Report precision and recall against my labels.
```

### P6: Answering and abstention (weeks 5–6)

```
Pipeline: vector search over claims, expand 1-2 hops, apply status as of the
question date, answer with prompts/status_aware_answer.txt. Retracted and superseded claims may appear
only as warnings, never as support. Output JSON with answer, supporting claim IDs,
warnings, evidence path and abstain flag. Verify every cited ID exists in the
retrieved set. Tune abstention on the dev set only.
```

### P7: Benchmark and evaluation (weeks 7–8)

```
Implement the benchmark format and rules in docs/PROJECT_GUIDE.md section 4. Implement
stale-claim leakage, R_a, coverage, abstention precision, propagation precision
and recall, citation faithfulness and answer correctness. Run all systems and
ablations with identical models. Report paired bootstrap 95% intervals grouped by
retracted paper. Save per-question outputs. Include results where we lose.
```

### P8: Demos (weeks 9–10)

```
Add thin demos: a clarifier asking at most 3 questions (prompts/clarifier.txt), a hypothesis built
from contradicting or missing edges (prompts/hypothesis_plan.txt), and a testable plan. Label all outputs
as unverified suggestions. Export 100 shuffled, system-blinded answers for the
human reviewer. Do not change the frozen core.
```

### P9: Reproducibility (weeks 11–12)

```
From a clean clone, reproduce the main results table with one command. Write a
README with data sources, snapshots, versions, costs and known limitations. List
every claim in my draft that has no matching result file.
```

### Reviewer prompt (use a fresh session at each gate)

```
Review this repository as a sceptical paper reviewer. Look for label leakage
between graph and benchmark, tuning on test data, unfair baselines, future
information used before the as_of date, invented citations, and metrics that
abstention can game. Give file and line for each problem. Do not fix anything.
```
