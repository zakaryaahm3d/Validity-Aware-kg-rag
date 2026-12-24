# Validity-Aware KG-RAG: Step-by-Step Guide

Original plan: `plan/project_plan.md` and `plan/project_plan.pdf`. This guide records proposed changes to it.

## 1. Fix these in the plan before building

These are my review findings. Items 1 to 5 affect whether the results will hold up.

| # | Problem | Fix |
| --- | --- | --- |
| 1 | **H1 is close to circular.** The system reads Retraction Watch and the benchmark labels come from it, so beating baselines that never see it proves little. | Add the baseline **vector RAG + retraction-list filter**. Your claim graph must beat this one, mainly on indirectly affected claims and supersession. |
| 2 | **Citing a retracted paper does not make a claim false.** | Propagation sets `at_risk` (needs review), never `retracted`. |
| 3 | **Propagation recall has no ground truth.** Retraction Watch labels only the notified papers. | Hand-label a sample of citing claims: depends on the retracted result, or not. Label unflagged ones too, to estimate misses. |
| 4 | **The status list is too small.** The data also has corrections, expressions of concern and reinstatements. | Add `corrected`, `concern`, `at_risk`. Let a reinstatement undo a retraction. |
| 5 | **Abstaining can game the scores.** A system that never answers has zero leakage. | Always report leakage and R_a together with coverage. Count uncontextualised retracted citations as a subset of supporting citations, so R_a stays between 0 and 1. |
| 6 | **Benchmark and annotation start too late** (week 7), and the 300 pairs are not scheduled. | Recruit the reviewer in week 1, label from week 3, freeze a dev set before tuning abstention in week 6. |
| 7 | **Seven baselines in two weeks is unlikely for one person.** | Required: vector RAG, vector RAG + filter, LightRAG, PaperQA2. Optional: the rest. Reword H1 from "all baselines" to the ones you run. |
| 8 | **General benchmarks use other corpora** than your subtopic. | Run LitQA2, ScholarQABench and GraphRAG-Bench on their own corpora, or drop one and say why. |
| 9 | **Retraction flags alone are no longer a novelty point.** A search today found an [implementation guide for retraction-aware biomedical RAG](https://intuitionlabs.ai/articles/retraction-aware-biomedical-rag-event-crosswalk) (Oct 2026) and a [small PubMed graph agent with retraction edges](https://github.com/Muhammad-Raza156/biomedical-research-agent). | Rest the novelty on claim-level status, measured propagation and the benchmark. Read both and cite or differentiate. |

## 2. Do this first (Dec 4 to 6)

1. Get the retraction data: download `retraction_watch.csv` into `data/` ([Crossref docs](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/)). A full `git clone` can drop on a weak connection. The file changes every working day, so record the download date.
2. Pick 3 candidate subtopics and count retractions in each:
   `python -m vakg subtopics data/retraction_watch.csv` for non-coding RNA by cancer type, or `python -m vakg count data/retraction_watch.csv "keyword1" "keyword2"` for other topics.
   Both match titles (and subjects for `count`) only, so treat them as rough screens.
3. Choose the subtopic with enough retractions (my suggested floor: 100 with a PubMed ID or DOI), 20–50k open-access papers, and a reviewer who knows it.
4. Email one biomedical reviewer. Agree on hours for about 300 claim pairs plus the answer review.
5. Run `python -m vakg demo` to see the pipeline on toy data.
6. Push this repository to GitHub, connect your agent to it, and start task P1 (see `../README.md`).

## 3. Weekly steps

Week 1 starts Monday Dec 7, 2026. Week 12 ends Feb 28, 2027. Do not move to the next block until its gate passes.

| Weeks (dates) | You do | Agent does (prompt) | Gate |
| --- | --- | --- | --- |
| 1–2 (Dec 7–20) | Fix subtopic; write one-page definitions of each status and relation; start reading topics 1–5; verify the sources you will cite | Corpus and labels (P1); baselines B0 and B1 (P2) | Corpus counts reported; both baselines answer 10 questions |
| 3–4 (Dec 21 – Jan 3) | Hand-check 100 claims; draft annotation guide; label first 50 pairs with reviewer | Extraction pilot on 500 papers, then graph and ledger (P3, P4) | Claim precision at least 0.80 (suggested); cost projection fits budget; agreement reported |
| 5–6 (Jan 4–17) | Label citing claims for propagation; write dev questions; finish the 300 pairs | Propagation (P5); answering and abstention (P6) | Dev set frozen; thresholds tuned on dev only |
| 7–8 (Jan 18–31) | Review test questions; read error cases | Benchmark, baselines, ablations (P7) | Results tables with confidence intervals; **scope freeze Jan 31** |
| 9–10 (Feb 1–14) | Run the blinded human review | Demos: clarifier, hypothesis, planning (P8) | Reviewer scores collected |
| 11–12 (Feb 15–28) | Write; repeat the novelty search; post preprint | Reproducibility pass (P9) | A clean clone reproduces the main table |

Also repeat the novelty search at the start of January and February.

## 4. Benchmark rules

- **Primary set (I1):** freeze at a snapshot date T (proposed 2024-01-01). Real questions use papers published by T whose retraction notice is dated after T. Injected retractions stay as a secondary set.
- **Flip pairs (I6):** each real question has an `as_of` before and after the notice; the answer must change if and only if supporting evidence changed.
- **Control:** every question also runs without retrieval, to measure poisoning (I2) and to detect pre-training knowledge of the retraction.

- Each question stores: text, `as_of` date, gold answer before and after the status change, supporting claim IDs, event type, and `real` or `injected`.
- Split by retracted paper, so one retraction never appears in both dev and test.
- Report real and injected sets separately.
- Include ordinary questions with no status change, to catch over-warning.
- Use only evidence and notices known by the `as_of` date.

## 5. Experiments

| Hypothesis | Compare | Report |
| --- | --- | --- |
| H1 | Full system vs B0, B1, LightRAG, PaperQA2 | Stale-claim leakage, R_a, coverage |
| H2 | Propagation vs direct flags | Propagation recall **and precision** |
| H3 | Graph vs vector RAG, split by ordinary and status questions | Correctness, citation faithfulness |
| Abstention | On vs off | Leakage against coverage curve |
| Ablations | No status edges; no propagation; no time; citation-count ranking | Change in each metric |

Use paired bootstrap intervals over questions, grouped by retracted paper.

## 6. When to stop and rethink

- Claim precision stays low after two prompt revisions: use abstracts only, or narrow the claim types.
- Full system does not beat B1 on status questions: report that, and focus the paper on propagation and the benchmark.
- Propagation precision is very low: restrict it to citations labelled `relies_on`, one hop.
- Supersession agreement is low (for example, kappa below 0.6): narrow the definition or report supersession as exploratory.

## 7. What was checked

I checked the Retraction Watch access route and columns against Crossref's documentation, and ran a short search for similar work. I did not verify the other links, figures or paper claims in your plan, including the 69k count. Verify each before citing it.

## 8. Updates after the first review

- Proposals I1 to I6 (time-travel benchmark, poisoning metrics, reason-aware status and others) are in `docs/ideas.md`, awaiting approval.
- I read extracts only of [Stale-Document Poisoning](https://arxiv.org/pdf/2609.31342) and [Arjomandi](https://arxiv.org/pdf/2611.10474); verify before citing.
- Retraction reasons matter: some retractions are administrative (such as duplicate publication) and do not show the findings are false.
