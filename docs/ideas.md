# Ideas I1 to I6 (approved by the owner on 2026-12-25; implemented in code)

I read only extracts of the papers cited here. Verify before citing them in the paper.

| # | Idea | Why | Cost and risk |

| --- | --- | --- | --- |
| I1 | **Time-travel benchmark.** Freeze the graph at snapshot date T. Ground truth is real notices dated after T. | Removes the "injected retractions look artificial" risk; uses real dates. Modelled on the frozen-then-compare design of [Arjomandi](https://arxiv.org/pdf/2611.10474). | Corpus must include papers retracted after T, with text available. LLM pretraining may already know the retraction, so report a no-retrieval control. |
| I2 | **Poisoning rate and applicability discrimination as metrics.** Poisoning: how often stale evidence flips an answer the model got right without retrieval. | [Stale-Document Poisoning](https://arxiv.org/pdf/2609.31342) shows one outdated document can overturn correct answers, and gives a 317-item reversal benchmark (87 medical). | Needs a no-retrieval run per question. Their data could serve as a sanity check. |
| I3 | **Validity-boundary evidence format.** Give the model each claim's status with explicit valid-from and valid-until dates, not bare dates. | Same paper: dates alone changed little, explicit boundaries let large models switch to the right answer. | Prompt change only; test as an ablation. |
| I4 | **Reason-aware status.** Split retractions by reason: finding-level (fabrication, data errors) versus administrative (duplicate publication, authorship). | A retraction is not always a statement that the findings are false. Example: a 2026 Scientific Reports retraction for redundancy with an arXiv preprint, where [all authors disagreed](https://www.nature.com/articles/s41598-026-36981-6). | Touches status rules, so it needs approval. Already recorded in the ledger cause; answers could warn differently. Reason keywords are unverified. |
| I5 | **Dependence-gated propagation, plus a citation-link baseline.** Report propagation against simply flagging every paper that cites a retracted one. | [Arjomandi](https://arxiv.org/pdf/2611.10474): citing a retracted paper is a weak signal (odds ratio about 3; 84% of later retractions cite no retracted paper). Raw links will have very low precision, so H2 needs this comparison. | One extra baseline. |
| I6 | **As-of flip test.** Ask the same question with `as_of` before and after a notice; the answer should change if and only if a supporting claim's status changed. | Directly measures validity awareness; parallels the fixed-evidence temporal subset in the poisoning paper. | Needs question pairs from I1. |

Also from the literature check: [a retraction-aware RAG implementation guide](https://intuitionlabs.ai/articles/retraction-aware-biomedical-rag-event-crosswalk) (Oct 2026) and [a small PubMed graph agent with retraction edges](https://github.com/Muhammad-Raza156/biomedical-research-agent) already cover document-level flags. Position the paper on claim-level status, propagation and the benchmark.

## Where each idea lives in the code
| # | Code | Tested |
| --- | --- | --- |
| I1 | `vakg/benchmark.py`: `time_travel_candidates`, `split_by_paper` | on fixtures; real count in `docs/p1_pilot_report.md` |
| I2 | `vakg/evaluate.py`: `poisoning_rate`, `applicability_discrimination` | on toy items; needs model runs |
| I3 | `Graph.status_intervals`, `retrieve.evidence_records`, `prompts/status_aware_answer.txt` | on toy graph; ablation needs model runs |
| I4 | `retracted_admin` status in `vakg/model.py`, set in `retraction.apply_notices` | fixtures and real reason vocabulary |
| I5 | `propagate.cite_link_flags`, `propagate.compare_flaggers` | on toy graph; real comparison needs claim labels |
| I6 | `benchmark.as_of_pair`, `evaluate.flip_accuracy` | on toy pairs; needs model answers |
