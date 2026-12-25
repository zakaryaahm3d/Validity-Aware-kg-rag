"""Rule-based claim extraction (no model). A cheap, deterministic stand-in for P3.

It keeps sentences that report a finding about a non-coding RNA: a result verb plus an RNA
mention, from the abstract and the Results, Discussion and Conclusion sections. It makes no
relation or direction judgement. Use it to run the whole pipeline on real data; P3 with a
language model replaces it, and the comparison between the two is itself a result.
"""
import re

from .ingest import RNA_PATTERN as _RNA
from .sources import _SENT

RNA_PATTERN = re.compile(_RNA, re.I)
RESULT = re.compile(
    r"\b(significantly|up-?regulat\w*|down-?regulat\w*|over-?express\w*|under-?express\w*|high(?:er)? expression|"
    r"low(?:er)? expression|promot\w*|inhibit\w*|suppress\w*|knock-?down|silenc\w*|associated with|correlat\w*|"
    r"increas\w*|decreas\w*|reduc\w*|enhanc\w*|predict\w*|sponge\w*|target\w*|bind\w*|regulat\w*|"
    r"induc\w*|attenuat\w*|facilitat\w*|mediat\w*)\b", re.I)
SKIP = re.compile(r"\b(we aimed|aim of|this study (?:aims|was designed)|were collected|was performed|"
                  r"were purchased|were cultured|was purchased|written informed consent|"
                  r"further (?:studies|research)|remains? (?:unclear|unknown)|"
                  r"have been (?:reported|shown|demonstrated)|has been (?:reported|shown))\b", re.I)
KEEP_SECTION = re.compile(r"abstract|result|finding|discussion|conclusion", re.I)


def is_claim(sentence):
    return (40 <= len(sentence) <= 450 and RNA_PATTERN.search(sentence) is not None
            and RESULT.search(sentence) is not None and not SKIP.search(sentence)
            and not re.search(r"\[\d+(?:[,–-]\s*\d+)*\]|\(\d+(?:[,–-]\s*\d+)*\)\.?$", sentence[-12:]))


def split_sentences(text):
    return [s.strip() for s in _SENT.split(text or "") if s.strip()]


def paper_claims(abstract, sections, cap=6):
    """[{text, source}] up to `cap`, abstract first, then Results and later sections."""
    out, seen = [], set()
    pieces = [("abstract", abstract)] + [(k, v) for k, v in (sections or {}).items()
                                         if k != "abstract" and KEEP_SECTION.search(k)]
    for name, text in pieces:
        if isinstance(text, list):
            text = " ".join(text)
        for s in split_sentences(text):
            key = s.lower()[:80]
            if key in seen or not is_claim(s):
                continue
            seen.add(key)
            out.append({"text": s, "source": name})
            if len(out) >= cap:
                return out
    return out
