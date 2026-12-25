# Validity-Aware KG-RAG for Biomedical Literature (draft, 2026-12-26)

Status: methods and retrieval-level results are real. Sections marked **[needs model run]** wait for P3 and P6 on a local GPU and for the human labels. Do not submit before they are filled.

## Abstract (draft)
Retrieval-augmented systems treat every retrieved paper as equally trustworthy, although papers are retracted, corrected or superseded after they are indexed. We build a claim-level ledger that records when each claim became valid, contested or retracted, and when the system learned it, and we evaluate retrieval as of a date. On 18,013 open papers on non-coding RNA in lung, liver, gastric and colorectal cancer, with 738 retractions, plain retrieval placed a retracted claim in 28% of evidence slots for questions about papers that were retracted later, and in 4 to 5% of slots (28 to 35% of questions) for ordinary questions; validity-aware retrieval removed all of them without losing any evidence that was still valid before the notice. **[needs model run: effect on answers, abstention, propagation precision]**

## 1. Contributions (to check against docs/related_work.md)
1. A time-travel benchmark built from real retractions dated after a snapshot (no injected errors): 334, 317 and 221 test questions at three snapshots.
2. As-of validity semantics with separate valid-time and record-time, and a reason-aware status for administrative retractions.
3. Propagation of invalidity along citations, with a dependence gate versus a citation-link baseline.
4. Measurements on a corpus of 866,717 citation sentences.
Closest prior work, PolyGraph (arXiv 2610.17719), cleans knowledge graphs after retraction but does not study as-of validity, citation networks, other statuses or reasons.

## 2. Data
PubMed Central open papers 2010 to 2026 matching non-coding RNA and one of four cancers: 18,013 papers, 15,704 with usable full text. Retractions from Retraction Watch (Crossref) plus PubMed `RetractionIn` links, because Retraction Watch alone missed 19% of PubMed-flagged retractions in our pilot. Citations from the full-text reference lists: 98.9% of 866,717 citation sentences identify the cited paper.

## 3. Method
Ledger, statuses and as-of query: `docs/definitions.md`, `vakg/model.py`. Claims: rule-based sentences for this draft (81,895); language-model extraction with exact-sentence validation is P3 **[needs model run]**. Retrieval: TF-IDF, then status filter. Questions: title of each paper published by T and retracted after T; 30 days before and after the notice.

## 4. Results so far
See `docs/p4_p7_report.md` (table, intervals, caveats). Propagation: 4,397 papers flagged by citation link, 1,166 by a text-proxy gate; gate quality against reviewer labels **[needs reviewer Sheet 1]**.

## 5. Threats to validity
- Questions derived from the retracted paper's title overstate exposure; ordinary-question exposure is the realistic figure.
- Paper-level retraction applied to all claims; claim-level or partial retraction is not modelled.
- Retraction Watch and PubMed are incomplete; Crossref not yet merged.
- Rule-based claims are noisy; language-model claims may differ.
- A language model may already know a retraction; a no-retrieval control is part of P6 **[needs model run]**.
- One field (non-coding RNA in four cancers), open-access papers only, which may differ from closed literature.
- Reason keywords unverified against the official list.
- Open-source corpus statistics describe 2010 to 2026 papers still indexed in PMC today.

## 6. Remaining plan
Run P3 on 50 then 500 papers, hand-check 100 claims; run `python -m vakg llm`; collect reviewer Sheets 1 to 3 and the blinded answer sheet; fill sections 4 and the abstract; repeat the novelty search in January and February; freeze scope on 2027-01-31.
