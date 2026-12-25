"""P3: claim extraction with a local open model (Ollama) or any function that maps prompt to text.

Quality gate: a claim is kept only if its source_sentence appears exactly (ignoring spaces and case)
in the text the model was given. Everything rejected is counted, never silently dropped.
"""
import csv
import json
import random
import re
import time
from collections import Counter
from pathlib import Path

PROMPT_FILE = Path(__file__).resolve().parent.parent / "prompts" / "claim_extraction.txt"
SECTION_OK = re.compile(r"abstract|result|conclusion|finding", re.I)
REQUIRED = ("text", "source_sentence")
MAX_CHARS = 6000


def norm(t):
    return re.sub(r"\s+", " ", t or "").strip().lower()


def chunks(text, limit=MAX_CHARS):
    """Split on sentence ends so no chunk exceeds `limit` characters."""
    out, cur = [], ""
    for sent in re.split(r"(?<=[.!?])\s+", text):
        if cur and len(cur) + len(sent) + 1 > limit:
            out.append(cur)
            cur = ""
        cur = f"{cur} {sent}".strip()
    return out + [cur] if cur else out


def parse_claims(raw):
    """First JSON list in the model output, or None if there is none."""
    for candidate in (raw, *re.findall(r"\[.*\]", raw or "", re.S)):
        try:
            data = json.loads(candidate)
        except (TypeError, ValueError):
            continue
        if isinstance(data, list):
            return data
    return None


def validate(claims, text):
    """(kept, counts of rejected). A claim must be a dict with text and an exact source sentence."""
    kept, bad, haystack = [], Counter(), norm(text)
    for c in claims:
        if not isinstance(c, dict) or not all(isinstance(c.get(k), str) and c.get(k) for k in REQUIRED):
            bad["malformed"] += 1
        elif norm(c["source_sentence"]) not in haystack:
            bad["source_sentence_not_in_text"] += 1
        else:
            kept.append(c)
    return kept, bad


def ollama_call(model, host="http://localhost:11434", timeout=600):
    """Return call(prompt) -> (text, tokens_in, tokens_out) using a local Ollama server."""
    import urllib.request

    def call(prompt):
        body = json.dumps({"model": model, "prompt": prompt, "stream": False,
                           "options": {"temperature": 0, "num_ctx": 8192}}).encode()
        req = urllib.request.Request(host + "/api/generate", body, {"Content-Type": "application/json"})
        d = json.loads(urllib.request.urlopen(req, timeout=timeout).read())
        return d.get("response", ""), d.get("prompt_eval_count", 0), d.get("eval_count", 0)
    return call


def extract_paper(sections, call, template=None):
    template = template or PROMPT_FILE.read_text(encoding="utf-8")
    claims, stats = [], Counter()
    for title, text in sections.items():
        if not SECTION_OK.search(title):
            continue
        for chunk in chunks(text):
            raw, tin, tout = call(template.replace("{section_text}", chunk))
            stats["calls"] += 1
            stats["tokens_in"] += tin
            stats["tokens_out"] += tout
            parsed = parse_claims(raw)
            if parsed is None:
                stats["unparseable_output"] += 1
                continue
            kept, bad = validate(parsed, chunk)
            stats.update(bad)
            stats["claims_kept"] += len(kept)
            claims += [{**c, "section": title} for c in kept]
    return claims, stats


def run_pilot(fulltext_jsonl, out_dir, call, n=500, seed=1, check_n=100):
    """Extract claims from n random papers; write claims.jsonl, check_sample.csv and stats.json."""
    papers = [json.loads(x) for x in Path(fulltext_jsonl).read_text(encoding="utf-8").splitlines() if x.strip()]
    papers = random.Random(seed).sample(papers, min(n, len(papers)))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    total, rows, t0 = Counter(), [], time.time()
    claims_path = out / "claims.jsonl"
    with open(claims_path, "w", encoding="utf-8") as fh:
        for i, p in enumerate(papers, 1):
            claims, st = extract_paper(p["sections"], call)
            total.update(st)
            total["papers"] += 1
            for c in claims:
                row = {"pmcid": p["pmcid"], **c}
                rows.append(row)
                fh.write(json.dumps(row) + "\n")
            fh.flush()
            if i % 10 == 0:
                print(f"{i}/{len(papers)} papers, {total['claims_kept']} claims, {time.time() - t0:.0f}s", flush=True)
    total["seconds"] = round(time.time() - t0)
    total["claims_per_paper"] = round(total["claims_kept"] / max(1, total["papers"]), 2)
    (out / "stats.json").write_text(json.dumps(dict(total), indent=1), encoding="utf-8")
    sample = random.Random(seed).sample(rows, min(check_n, len(rows)))
    with open(out / "check_sample.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "pmcid", "section", "claim", "source_sentence", "correct (yes/no)", "error_type", "notes"])
        for i, r in enumerate(sample, 1):
            w.writerow([i, r["pmcid"], r["section"], r["text"], r["source_sentence"], "", "", ""])
    return dict(total)
