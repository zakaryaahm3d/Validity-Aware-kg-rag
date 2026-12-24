# Task specs (written from the agent's side)

Each task: what I will do, when it is done, and how I check it. The owner starts a task
by saying "do P1" (or the next one). I stop after each one for the owner's go-ahead.
Prompts for models inside the system are in `prompts/`.

## P1 Corpus and labels (weeks 1-2)
**I will:** (a) load Retraction Watch notices and match them to papers by PMID, then DOI;
(b) download PubMed records and PMC open-access full text for the subtopic through
official NCBI services; (c) pull citation edges with context sentences from Semantic
Scholar or OpenAlex, without trusting OpenAlex's retraction flag.
**Done when:** a report lists papers, share with full text, notices by type, unmatched
rows, citation edges and share with context; notice records themselves are excluded
from evidence.
**I check:** unit tests on fixtures; a first real run whose parse failures I read by hand.
**Status:** (a) and (b) done and run on a real 245-paper pilot. (c) replaced: citation edges and sentences come from the PMC full texts' own reference lists, which needs no key and gives the sentences. Not done: the full-corpus download, reference resolution for the 53% of references without IDs, and Crossref as a third retraction source. Results: `docs/p1_pilot_report.md`.

## P2 Baselines (weeks 1-2)
**I will:** build B0 (chunk, embed, FAISS, cited answers) and B1 (B0 plus removal of papers
retracted as of the question date) with identical model, chunks and k; then add
a citation-link-flag baseline (I5 in `docs/ideas.md`, if approved), LightRAG and PaperQA2, recording versions.
**Done when:** B0 and B1 answer 10 hand-written questions with citations.
**I check:** B1 differs from B0 only by the filter; same seed and settings logged.

## P3 Claim extraction pilot (weeks 3-4)
**I will:** extract claims from 500 papers with `prompts/claim_extraction.txt`, keep only
claims whose source sentence appears exactly in the paper, and export 100 random
claims to CSV for the owner to mark correct or not.
**Done when:** extraction failure rate, tokens, time and projected full-corpus cost are reported.
**I check:** exact-match validator tested; sample drawn with a fixed seed. I stop after this.
**How it runs (owner's choice):** an open 7-8B instruction model on the owner's GPU through Ollama. The owner runs `python -m vakg extract OUT_DIR MODEL 500` after the bulk download is on their computer, then sends me `p3/stats.json` and the hand-checked `p3/check_sample.csv`. I have no GPU or model key here, so the script is tested with a fake model only.

## P4 Graph and status ledger (weeks 3-4)
**I will:** extend `vakg/model.py`, add a FAISS index over claims, propose claim pairs by embedding
similarity and shared entities, and label them with `prompts/claim_relation.txt`.
**Done when:** `status(claim, as_of)` is reproducible for any past date; reinstatement undoes a retraction (tested).
**I check:** ledger stays append-only; tests for every status rule.

## P5 Propagation (weeks 5-6)
**I will:** label citations with `prompts/citation_dependency.txt` and mark dependent claims
`at_risk` only, with score and path; threshold and hops configurable (start at 1 hop);
export flagged and unflagged citing claims for hand labelling.
**Done when:** precision and recall against the owner's labels are reported.
**I check:** the prompt never sees retraction status; raw citation-link flagging is reported as a comparison.

## P6 Answering and abstention (weeks 5-6)
**I will:** search claims, expand 1-2 hops, apply status as of the question date, answer with
`prompts/status_aware_answer.txt` and return JSON (answer, support IDs, warnings, path, abstain).
**Done when:** every cited ID exists in the retrieved set; stale claims appear only as warnings.
**I check:** abstention tuned on the dev set only.

## P7 Benchmark and evaluation (weeks 7-8)
**I will:** implement the benchmark in `docs/PROJECT_GUIDE.md` section 4, all metrics, all
systems and ablations with identical models, and paired bootstrap intervals grouped by retracted paper.
**Done when:** per-question outputs are saved and results where we lose are reported too.
**I check:** no future information before `as_of`; no retracted paper in both dev and test.

## P8 Demos (weeks 9-10)
**I will:** add the clarifier (at most 3 questions), a hypothesis from conflicting or missing
edges, a testable plan, and 100 shuffled, system-blinded answers for the human reviewer.
**Done when:** demos run and are labelled as unverified suggestions; the core is untouched.

## P9 Reproducibility (weeks 11-12)
**I will:** make one command reproduce the main table from a clean clone, write the README
with sources, snapshots, versions and costs, and list every claim in the draft without a result file.
**I check:** I run it myself in a fresh directory.

## Reviewer pass (at each gate, in a fresh session)
I review the repo as a sceptical paper reviewer: label leakage between graph and
benchmark, tuning on test data, unfair baselines, future information, invented citations, and
metrics that abstention can game. I list file and line for each problem and fix nothing.
