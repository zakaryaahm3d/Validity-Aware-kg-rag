# Annotation guide for the biomedical reviewer

Thank you for helping. You label short text; you do not need to know anything about our system.
Please work alone and do not look up whether any cited paper was retracted.

## Sheet 1: citation dependence (`labelling/propagation_sheet.csv`, 200 rows)
Each row is one sentence from a paper that cites another paper. Fill two columns.

**label**
- `relies_on`: the sentence builds on the cited finding (it uses it as a premise, a method choice, or a reason for its own experiment or conclusion).
- `mentions`: background, a list of examples, or one of many references. Removing the citation would not change the sentence's point.
- `disputes`: the sentence questions or contradicts the cited finding.
- `unclear`: you cannot tell from the sentence alone.

**finding_needed**: `yes` if the sentence would be wrong or unsupported were the cited finding false;
`no` if it would still stand; `unsure` otherwise.

Judge only the sentence in the row. If one sentence cites several papers, judge the one named in `cited_ref`.
Write in `notes` anything odd: a sentence cut in the wrong place, a missing reference, or a case where you
hesitated between two labels. Those notes help us define the labels better.

## Sheet 2: claim checking (`check_sample.csv`, 100 rows, after the extraction pilot)
Each row is a claim a model extracted, with the sentence it came from.
- `correct (yes/no)`: does the claim accurately state a finding that this paper itself reports?
- `error_type` if `no`: `not_a_finding` (background, method, or someone else's result), `changed_meaning`,
  `too_general`, `too_specific`, or `other`.

## Sheet 3: claim pairs (about 300 rows, later)
Two claims on the same topic. Choose `supports`, `refutes`, `extends`, `supersedes` or `unrelated`.
`supersedes` is narrow: the later claim answers the same question with clearly stronger evidence and replaces
the earlier conclusion. Being newer is not enough. Definitions with examples: `docs/definitions.md`.
We will measure how often two reviewers agree, so please do not discuss rows with anyone.

## Time
Sheet 1: roughly 2 to 3 hours. Tell us your estimate after the first 20 rows.
