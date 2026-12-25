"""Steps that need a language model (P4 relations, P6 answers, P8 blinded review sheet).

Each function takes `call(prompt) -> (text, tokens_in, tokens_out)`, as vakg.extract.ollama_call
returns, so a local model and a test double work the same. Prompts are filled with str.replace
because they contain literal JSON braces.
"""
import csv
import json
import random
import re
from pathlib import Path

from .evaluate import bootstrap_ci
from .model import USABLE
from .retrieve import evidence_records

PROMPTS = Path(__file__).resolve().parent.parent / "prompts"


def fill(name, **kw):
    t = (PROMPTS / name).read_text(encoding="utf-8")
    for k, v in kw.items():
        t = t.replace("{" + k + "}", str(v))
    return t


def parse_obj(raw):
    """First JSON object in the model output, or None."""
    for cand in (raw, *re.findall(r"\{.*\}", raw or "", re.S)):
        try:
            d = json.loads(cand)
        except (TypeError, ValueError):
            continue
        if isinstance(d, dict):
            return d
    return None


def answer_one(question, as_of, g, pool, call, mode, k=10):
    """mode 'plain': top-k by relevance, no status. mode 'valid': status-aware evidence with
    validity boundaries (I3), wide pool, usable claims plus warnings."""
    if mode == "plain":
        ids = [c for c, _ in pool[:k]]
        ev = [{"id": c, "text": g.claims[c].text} for c in ids]
        prompt = fill("plain_answer.txt", as_of=as_of, question=question, evidence=json.dumps(ev, indent=1))
    else:
        usable, other = [], []
        for c, _ in pool:
            (usable if g.status(c, as_of) in USABLE else other).append(c)
            if len(usable) >= k:
                break
        ids = usable[:k] + other[:5]
        prompt = fill("status_aware_answer.txt", as_of=as_of, question=question,
                      evidence=json.dumps(evidence_records(g, ids, as_of), indent=1))
    raw, tin, tout = call(prompt)
    out = parse_obj(raw) or {}
    shown = set(ids)
    cited = [c for c in out.get("support_ids", []) if isinstance(c, str)]
    return {"mode": mode, "as_of": str(as_of), "answer": out.get("answer", ""), "abstain": bool(out.get("abstain", False)),
            "support_ids": cited, "support_not_in_evidence": [c for c in cited if c not in shown],
            "warnings": out.get("warnings", []), "parsed": bool(out), "evidence_ids": ids,
            "tokens": tin + tout}


def answer_questions(g, idx, questions, call, out_jsonl, k=10):
    """questions: dicts with id, title, before, after. Resumable: finished ids are skipped."""
    out = Path(out_jsonl)
    done = {json.loads(x)["key"] for x in out.read_text(encoding="utf-8").splitlines() if x.strip()} if out.exists() else set()
    with open(out, "a", encoding="utf-8") as fh:
        for q in questions:
            for tag in ("before", "after"):
                as_of = q[tag]
                pool = idx.search(q["title"], as_of)
                for mode in ("plain", "valid"):
                    key = f"{q['id']}|{tag}|{mode}"
                    if key in done:
                        continue
                    r = answer_one(q["title"], as_of, g, pool, call, mode, k)
                    fh.write(json.dumps({"key": key, "qid": q["id"], "kind": q["kind"], "tag": tag, **r}) + "\n")
                    fh.flush()


def poisoned(g, rec):
    """True if the answer relies on a claim that is not usable at its date."""
    from datetime import date
    as_of = date.fromisoformat(rec["as_of"])
    return any(g.status(c, as_of) not in USABLE for c in rec["support_ids"] if c in g.claims)


def score_answers(g, answers_jsonl):
    """Reliance on unusable evidence and abstention, by system, with intervals (I2 style)."""
    rows = [json.loads(x) for x in Path(answers_jsonl).read_text(encoding="utf-8").splitlines() if x.strip()]
    out = {}
    for mode in ("plain", "valid"):
        for tag in ("before", "after"):
            part = [r for r in rows if r["mode"] == mode and r["tag"] == tag and not r["abstain"]]
            out[f"{mode}_{tag}"] = {
                "answered": len(part),
                "relies_on_unusable": bootstrap_ci([float(poisoned(g, r)) for r in part]),
                "unparseable": sum(not r["parsed"] for r in rows if r["mode"] == mode and r["tag"] == tag),
                "invented_ids": sum(bool(r["support_not_in_evidence"]) for r in part),
                "abstain_rate": bootstrap_ci([float(r["abstain"]) for r in rows if r["mode"] == mode and r["tag"] == tag])}
    return out


def blind_sheet(answers_jsonl, out_dir, n=100, seed=1):
    """P8: reviewer sheet. For each question at the AFTER date, two answers in random order,
    no system names and no status or retraction information. The key stays private."""
    rows = [json.loads(x) for x in Path(answers_jsonl).read_text(encoding="utf-8").splitlines() if x.strip()]
    by = {}
    for r in rows:
        if r["tag"] == "after":
            by.setdefault(r["qid"], {})[r["mode"]] = r
    qids = sorted(q for q, d in by.items() if len(d) == 2)
    rng = random.Random(seed)
    qids = rng.sample(qids, min(n, len(qids)))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "answer_sheet.csv", "w", encoding="utf-8", newline="") as fs, \
            open(out / "answer_key_DO_NOT_SHARE.csv", "w", encoding="utf-8", newline="") as fk:
        ws, wk = csv.writer(fs), csv.writer(fk)
        ws.writerow(["id", "question", "answer A", "answer B", "better (A/B/tie)", "A is reliable (yes/no)",
                     "B is reliable (yes/no)", "notes"])
        wk.writerow(["id", "qid", "A_is", "B_is"])
        for i, q in enumerate(qids, 1):
            order = ["plain", "valid"]
            rng.shuffle(order)
            text = lambda m: by[q][m]["answer"] or ("(declined to answer)" if by[q][m]["abstain"] else "")
            ws.writerow([i, q, text(order[0]), text(order[1]), "", "", "", ""])
            wk.writerow([i, q, *order])
    return {"rows": len(qids)}


def label_dependence(sheet_csv, call, out_csv):
    """Model labels for Sheet 1 (prompt B3), to compare with the reviewer. The model sees no
    retraction information. Rows are citing sentence only: cited finding is not available."""
    with open(sheet_csv, encoding="utf-8", newline="") as fh, open(out_csv, "w", encoding="utf-8", newline="") as fo:
        w = csv.writer(fo)
        w.writerow(["id", "model_label", "confidence", "evidence_span"])
        for row in csv.DictReader(fh):
            prompt = fill("citation_dependency.txt", claim=row["sentence"], context=row["sentence"],
                          cited_claim="(not available; judge from the sentence)")
            d = parse_obj(call(prompt)[0]) or {}
            w.writerow([row["id"], d.get("label", "unparsed"), d.get("confidence", ""), d.get("evidence_span", "")])


def relate_pairs(g, idx, call, out_jsonl, n=500, seed=1, per_claim=1):
    """P4: relation labels for the closest claim pair from different papers (prompt B2)."""
    import numpy as np
    rng = random.Random(seed)
    ids = rng.sample(list(g.claims), min(n, len(g.claims)))
    pos = {c: i for i, c in enumerate(idx.ids)}
    with open(out_jsonl, "w", encoding="utf-8") as fh:
        for a in ids:
            sims = (idx.X @ idx.X[pos[a]].T).toarray().ravel()
            for j in np.argsort(-sims)[1:30]:
                b = idx.ids[j]
                if g.claims[b].paper_id == g.claims[a].paper_id or sims[j] < 0.3:
                    continue
                ca, cb = sorted((g.claims[a], g.claims[b]), key=lambda c: c.published)
                prompt = fill("claim_relation.txt", date_a=ca.published, design_a="unknown", claim_a=ca.text,
                              sentence_a=ca.source_sentence, date_b=cb.published, design_b="unknown",
                              claim_b=cb.text, sentence_b=cb.source_sentence)
                d = parse_obj(call(prompt)[0]) or {}
                fh.write(json.dumps({"a": ca.id, "b": cb.id, "similarity": float(sims[j]),
                                     "relation": d.get("relation", "unparsed"), "reason": d.get("reason", ""),
                                     "confidence": d.get("confidence", "")}) + "\n")
                break
