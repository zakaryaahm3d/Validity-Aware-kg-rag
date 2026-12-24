# P1 pilot report (2026-12-25, run by the agent on real data)

**What ran:** gastric-cancer slice of the provisional subtopic (non-coding RNA in cancer).
PubMed query restricted to papers in PubMed Central (PMC), 2010 to 2026. Sample: 150 random
papers plus 100 of the PubMed-flagged retracted ones (245 unique). Retraction Watch file
downloaded 2026-12-25 (74,926 rows). Command: `ingest_corpus(["gastric"], ...)` in `vakg/ingest.py`.

**The sample is enriched with retracted papers on purpose, so rates below are not population rates.**

## Corpus sizing (PubMed, 2010 to 2026, in PMC)
| Cancer | Papers in PMC | Retracted and in PMC |
| --- | --- | --- |
| lung | 5,197 | 222 |
| liver | 5,406 | 208 |
| gastric | 3,357 | 183 |
| colorectal | 5,033 | 158 |
| breast | 6,062 | 159 |
| glioma | 3,009 | 136 |
| osteosarcoma | 1,562 | 138 |

No single cancer type reaches the plan's 20k. Lung + liver + gastric + colorectal gives about 19k
papers (overlaps not removed) and about 770 retracted ones. This is a provisional choice for the owner.
"In PMC" is not the same as open-access licence; the licence subset is smaller and not yet counted.

## Retraction sources disagree
| | Papers |
| --- | --- |
| Flagged retracted by PubMed | 103 |
| Also found in Retraction Watch | 83 (81%) |
| In PubMed but missing from Retraction Watch | 20 (19%) |
| In Retraction Watch but not flagged by PubMed | 0 |

I checked the 20 by title: 19 are absent from the Retraction Watch file and one has only an
expression of concern there. So the matcher is not the cause. The PubMed-only notices skew recent
(2024 to 2026), which fits a reporting lag. The plan's "treat Retraction Watch as ground truth"
is therefore too strong. `notices_from_pubmed_links` now adds PubMed's own retraction links as
a second source (dated from the notice record). Crossref's API is a third source, not yet used.

## Full text and citation sentences
- Open full text from Europe PMC: 214 of 245 papers (87%). The other 31 returned server errors or
  no document; I cannot tell which from the logs.
- Citation sentences extracted from the full texts' own reference lists: 10,201 (median 206
  characters) from 198 citing papers.
- 4,837 (47%) have a cited PMID or DOI in the reference list. The rest need reference resolution.
- 88 sentences cite a paper that Retraction Watch lists as retracted, in 44 of the 198 citing papers.
  Only 19 of these sentences are dated after the notice. Many citing papers are themselves retracted
  (the sample is enriched), so this likely overstates the field-wide rate.
- Semantic Scholar was not needed and returned HTTP 429 without a key.

## Reason classes (I4)
Of the 84 Retraction Watch notices in the sample, 83 are finding-level (`unreliable`) and 1 `unclear`; none is
administrative. In this subtopic I4 will matter little. Across the whole file, 6,810 retraction
rows are administrative-only, so it matters more in other fields.

## Time-travel questions (I1), real retractions only
Papers published by the snapshot date T with a retraction notice dated after T, using both sources:

| Snapshot T | Candidates in this 245-paper sample |
| --- | --- |
| 2022-01-01 | 66 |
| 2023-01-01 | 61 |
| 2024-01-01 | 42 |

With Retraction Watch alone, T = 2024-01-01 gave 23. The whole corpus will have more, but I do not extrapolate
because the sample is enriched.

## Known problems and limits
- Reference lists without IDs (53%) limit citation edges; author-year lists produce some very long
  sentences (about 6% of sentences are shorter than 25 or longer than 800 characters).
- Sentences are split by a simple rule; not every split is clean (321 end without punctuation).
- No claim extraction has run yet (needs a model and budget), so nothing here measures claim quality.
- I did not download the full 19k corpus: Europe PMC full text arrived at about 12 documents a minute
  in this environment, so a full download takes hours. Re-run `ingest_corpus` with larger `n_random`; the cache makes it resumable.
