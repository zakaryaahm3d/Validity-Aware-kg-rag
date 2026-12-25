# P4 to P7 on the real corpus, without a language model (2026-12-26)

Command: `python -m vakg realrun data/full results` (about 2 minutes). Numbers below are the
**test split** (split by retracted paper, so a retraction never sits in both parts); the file
`results/realrun_report.json` holds dev, test and all.

## What was built
- **Claims (P3 stand-in, `vakg/rules.py`):** sentences that report a finding about a non-coding RNA, taken from the abstract and Results, Discussion and Conclusion sections, at most 6 per paper. 81,895 claims from 16,287 papers. This is a noisy rule-based extractor. It is not the language-model extraction of P3, which still needs your GPU.
- **Ledger (P5, `vakg/realrun.py`):** 4,331 events from the 738 retractions and other notices, one event per claim, dated by the notice. `recorded_at` is the notice date.
- **Retrieval (P6):** TF-IDF over claims, as of a date (claims published later are invisible). Two systems: plain retrieval (top 10) and validity-aware retrieval (top 10 usable claims; retracted, concern and at-risk claims go to a warnings list).
- **Questions (P7, I1):** for snapshot T, every paper published by T and retracted after T becomes a question (its title). Each has one date 30 days before the notice and one 30 days after (I6). The same number of ordinary questions (papers never flagged) is the control.

## Results (test split)
| | T=2022-01-01 | T=2023-01-01 | T=2024-01-01 |
|---|---|---|---|
| Retracted-later questions / ordinary | 334 / 320 | 317 / 301 | 221 / 209 |
| Plain retrieval: share of top-10 slots that are retracted, after notice | 0.283 [0.263, 0.303] | 0.283 [0.263, 0.303] | 0.278 [0.254, 0.303] |
| Plain retrieval: questions with at least one retracted claim in the top 10 | 0.901 | 0.896 | 0.891 |
| Ordinary questions: share of slots retracted | 0.040 [0.032, 0.048] | 0.039 [0.031, 0.048] | 0.053 [0.042, 0.065] |
| Ordinary questions: at least one retracted claim in top 10 | 0.278 | 0.276 | 0.354 |
| Validity-aware: retracted slots in support set | 0 | 0 | 0 |
| Validity-aware: usable evidence kept before the notice | 1.00 | 1.00 | 1.00 |
| Validity-aware: abstains (retracted-later / ordinary) | 0 / 0 | 0 / 0 | 0 / 0 |
| Flip test, support changes when and only when a claim lost status | accuracy 1.00 | 1.00 | 1.00 |
| Flip test, plain retrieval (never changes) | accuracy 0.61, recall 0 | 0.59, recall 0 | 0.59, recall 0 |

Intervals are 95% bootstrap intervals over questions.

## How to read this honestly
1. **The 0.28 and 0.90 figures are inflated on purpose.** The question is the retracted paper's own title, so its claims rank high. They show the worst case of someone asking about a retracted paper's topic. The realistic figure is the ordinary-question row: about 4 to 5% of slots, and 28 to 35% of questions, put at least one retracted claim in front of a model.
2. **The validity-aware zeros hold by construction.** A filter on the ledger cannot return a retracted claim. The result that matters is that it costs nothing before the notice (retention 1.00) and almost never leaves a question without support. Abstention never triggers because the pool holds 400 candidates. The abstention threshold therefore could not be tuned on dev; it matters only when a model answers.
3. **The flip test is trivially perfect for retrieval.** Its value is for model answers (P6), where it can fail.
4. **No claim here is about answer quality.** A model may still cite a warned claim, ignore status, or know a retraction from pre-training. That needs the GPU run (`python -m vakg llm`, section "Next").
5. **Paper-level retraction applied to every claim of the paper** (known simplification). Partial retractions and corrections are not separated.
6. Reason-aware status (I4) cannot be evaluated yet: the test split holds 1 administrative retraction at T=2022 and none later. The reason rules are also unchecked against Retraction Watch's official list.

## Propagation (P5, I5) on real citations
`python -m vakg propproxy data/full`:
- 9,031 citation sentences cite a paper that was retracted later, written before the notice.
- The citation-link baseline flags **4,397 citing papers**.
- A text-proxy gate (not in Introduction or Background, and a wording cue such as "based on", "as previously reported", "we selected") keeps **1,166 (26.5%)**.
- The reviewer's Sheet 1 labels are the real gate. `python -m vakg scoresheet SHEET.csv` scores the proxy against them once the label column is filled. H2 is untested until then.

## Related work found today (novelty check, 2026-12-26)
See `docs/related_work.md`. The closest new item is arXiv 2610.17719 ("Keep Your Receipts"), which also uses real PubMed oncology retractions but studies knowledge-graph cleanup.
