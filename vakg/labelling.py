"""Labelling sheets for the human reviewer. The reviewer never sees retraction information."""
import csv
import json
import random
from pathlib import Path


def propagation_sheet(citations_jsonl, out_dir, n_flagged=100, n_control=100, seed=1):
    """Sentences that cite a retracted paper, plus control sentences, as one shuffled sheet.

    sheet.csv goes to the reviewer. key.csv (retraction facts) stays with the owner so the
    reviewer's dependence labels are not influenced by retraction status.
    """
    cites = [json.loads(x) for x in Path(citations_jsonl).read_text(encoding="utf-8").splitlines() if x.strip()]
    cites = [c for c in cites if (c["cited_pmid"] or c["cited_doi"]) and 30 <= len(c["sentence"]) <= 600]
    rng = random.Random(seed)
    after = [c for c in cites if c["cited_rw_retracted_on"] and c["cites_after_notice"]]
    before = [c for c in cites if c["cited_rw_retracted_on"] and not c["cites_after_notice"]]
    others = [c for c in cites if not c["cited_rw_retracted_on"]]
    rng.shuffle(after)
    rng.shuffle(before)
    half = n_flagged // 2
    flagged = after[:half] + before[:n_flagged - min(len(after), half)]
    flagged += [c for c in after[half:] if len(flagged) < n_flagged][:n_flagged - len(flagged)]
    chosen = [(c, "cites_retracted") for c in flagged] + [(c, "control") for c in rng.sample(others, min(n_control, len(others)))]
    rng.shuffle(chosen)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "propagation_sheet.csv", "w", newline="", encoding="utf-8") as a, \
            open(out / "propagation_key_DO_NOT_SHARE.csv", "w", newline="", encoding="utf-8") as b:
        wa, wb = csv.writer(a), csv.writer(b)
        wa.writerow(["id", "section", "sentence", "citing_pmid", "cited_ref",
                     "label (relies_on/mentions/disputes/unclear)", "finding_needed (yes/no/unsure)", "notes"])
        wb.writerow(["id", "group", "cited_retracted_on", "citing_date", "cites_after_notice"])
        for i, (c, group) in enumerate(chosen, 1):
            wa.writerow([i, c["section"], c["sentence"], c["citing_pmid"], c["cited_pmid"] or c["cited_doi"], "", "", ""])
            wb.writerow([i, group, c["cited_rw_retracted_on"], c["citing_date"], c["cites_after_notice"]])
    return {"cites_retracted": len(flagged), "of_which_after_notice": sum(c["cites_after_notice"] for c in flagged),
            "control": len(chosen) - len(flagged)}
