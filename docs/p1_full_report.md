# P1 full run: four cancers pooled (2026-12-25)

Corpus: non-coding RNA in lung, liver, gastric and colorectal cancer, PubMed Central, 2010 to 2026.
Command: `python -m vakg bulk data/retraction_watch.csv data/full lung,liver,gastric,colorectal`

| Measure | Value |
|---|---|
| Unique papers | 18,013 |
| Papers with usable open full text (NCBI body at least 500 characters) | 15,704 (87.2%) |
| Retracted by any source (Retraction Watch notice or PubMed link) | 738 |
| Of these flagged in PubMed | 732 |
| Matched to Retraction Watch notice records | 568 |
| Citation sentences | 866,717 |
| Sentences with a cited PMID or DOI | 857,521 (98.9%) |
| Sentences citing a paper that Retraction Watch lists as retracted | 11,182 |
| of which written after the notice date | 2,151 |
| Distinct citing papers that cite a retracted paper | 5,182 (1,372 after the notice) |

Time-travel candidates (Retraction Watch notices after snapshot T, one per retracted paper in the corpus):
T=2022-01-01: 377, T=2023-01-01: 331, T=2024-01-01: 193. Reason classes at 2022: 367 unreliable, 9 unclear, 1 administrative.
These counts use Retraction Watch only; PubMed links add more (see pilot). Counts are large enough for H1 and RQ1.

## What this changes
- The pilot's "53% of references unresolved" was a Europe PMC artefact. NCBI reference lists resolve 98.9%.
- Retraction Watch alone is not complete ground truth (pilot: 19% of PubMed-flagged retractions absent). Crossref is not yet a third source.
- 2,151 post-notice citation sentences are the pool for Sheet 1 (reviewer decides whether the citing claim relies on the retracted work). 200 rows were sampled with a fixed seed: 100 citing a retracted paper (50 after notice) and 100 controls.

## Not yet done
- Reason-keyword rules not checked against Retraction Watch's official reason list.
- Only abstract and section text kept; the raw data stays outside the repo (about 300 MB; rerun the command to rebuild).
- P3, answering, I2/I3/I5/I6 on real claims need a model on the owner's GPU.
