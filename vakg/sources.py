"""P1: cached, polite HTTP access and parsers for PubMed XML and PMC (JATS) full text."""
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

NCBI = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
NOT_FOUND = "__404__"


class Fetcher:
    """GET with an on-disk cache, a minimum gap between calls and retries on 429/5xx."""

    def __init__(self, cache_dir, min_interval=0.5, email=None):
        self.dir = Path(cache_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.gap, self.last = min_interval, 0.0
        self.email = email or os.environ.get("VAKG_EMAIL", "")
        self.live_calls = 0

    def get(self, url, params=None, store=True):
        if params:
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
        path = self.dir / hashlib.sha1(url.encode()).hexdigest()
        err = path.with_suffix(".err")
        if err.exists():
            raise RuntimeError(f"cached failure for {url}")
        if path.exists():
            text = path.read_text(encoding="utf-8")
            return None if text == NOT_FOUND else text
        for attempt in range(5):
            time.sleep(max(0.0, self.gap - (time.time() - self.last)))
            self.last = time.time()
            self.live_calls += 1
            req = urllib.request.Request(url, headers={
                "User-Agent": f"vakg-research/0.1 (mailto:{self.email or 'unset'})"})
            try:
                text = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace")
                if store:
                    path.write_text(text, encoding="utf-8")
                return text
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    path.write_text(NOT_FOUND, encoding="utf-8")
                    return None
                if e.code not in (429, 500, 502, 503, 504):
                    raise
            except (urllib.error.URLError, TimeoutError):
                pass
            time.sleep(2 ** attempt)
        err.write_text("failed", encoding="utf-8")   # delete the .err file to retry
        raise RuntimeError(f"giving up on {url}")


# ------------------------------------------------------------------ PubMed
def pubmed_search(fetcher, term, retmax=10000):
    params = {"db": "pubmed", "retmode": "json", "retmax": retmax, "term": term}
    if fetcher.email:
        params["email"] = fetcher.email
    data = json.loads(fetcher.get(NCBI + "esearch.fcgi", params))
    return data["esearchresult"]["idlist"]


def pubmed_fetch(fetcher, pmids, batch=100):
    out = []
    for i in range(0, len(pmids), batch):
        params = {"db": "pubmed", "retmode": "xml", "id": ",".join(pmids[i:i + batch])}
        out += parse_pubmed_xml(fetcher.get(NCBI + "efetch.fcgi", params))
    return out


def _text(el):
    return "".join(el.itertext()).strip() if el is not None else ""


def parse_pubmed_xml(xml_text):
    records = []
    for art in ET.fromstring(xml_text).iter("PubmedArticle"):
        cit = art.find("MedlineCitation")
        ids = {e.get("IdType"): (e.text or "").strip() for e in art.findall("PubmedData/ArticleIdList/ArticleId")}
        pub = art.find("PubmedData/History/PubMedPubDate[@PubStatus='pubmed']")
        year = _text(cit.find("Article/Journal/JournalIssue/PubDate/Year"))
        if not year:
            m = re.match(r"\d{4}", _text(cit.find("Article/Journal/JournalIssue/PubDate/MedlineDate")))
            year = m.group(0) if m else ""
        if pub is not None and pub.findtext("Year"):
            published = "%s-%02d-%02d" % (pub.findtext("Year"), int(pub.findtext("Month") or 1), int(pub.findtext("Day") or 1))
        else:
            published = f"{year}-01-01" if year else ""
        records.append({
            "pmid": _text(cit.find("PMID")), "doi": ids.get("doi", "").lower(), "pmcid": ids.get("pmc", ""),
            "title": _text(cit.find("Article/ArticleTitle")),
            "abstract": " ".join(_text(t) for t in cit.findall("Article/Abstract/AbstractText")),
            "year": year, "published": published,
            "pub_types": [_text(t) for t in cit.findall("Article/PublicationTypeList/PublicationType")],
            "links": [(c.get("RefType"), _text(c.find("PMID")))
                      for c in cit.findall("CommentsCorrectionsList/CommentsCorrections")
                      if c.get("RefType") in ("RetractionIn", "RetractionOf", "ExpressionOfConcernIn",
                                              "ErratumIn", "PartialRetractionIn", "PartialRetractionOf")],
        })
    return records


# ------------------------------------------------------------------ full text (JATS)
def fulltext_xml(fetcher, pmcid):
    """Open-access full text from Europe PMC, or None when it is not available."""
    return fetcher.get(f"{EPMC}{pmcid}/fullTextXML")


def _para_text(el, marks):
    """Text of a paragraph; each bibliographic xref becomes a marker [[R:rid1 rid2]] and its own text."""
    parts = [el.text or ""]
    for child in el:
        if child.tag == "xref" and child.get("ref-type") == "bibr":
            marks.append(child.get("rid", ""))
            parts.append(f"\x01{child.get('rid', '')}\x02{_text(child)}")
        else:
            parts.append(_para_text(child, marks))
        parts.append(child.tail or "")
    return "".join(parts)


# Split after . ! ? before a capital, a citation marker, or a lowercase gene-style name (miR-195, lncRNA...)
_SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\x01]|mi[Rr]-?\d|lnc|circ|hsa-)")


def extract_citation_contexts(xml_text):
    """[{rid, sentence, section, cited_pmid, cited_doi}] for every in-text citation sentence."""
    root = ET.fromstring(xml_text)
    refs = {}
    for ref in root.iter("ref"):
        pubids = {p.get("pub-id-type"): (p.text or "").strip() for p in ref.iter("pub-id")}
        refs[ref.get("id")] = {"pmid": pubids.get("pmid", ""), "doi": pubids.get("doi", "").lower()}
    out = []
    body = root.find(".//body")
    if body is None:
        return out
    for sec in body.iter("sec"):
        title = _text(sec.find("title"))
        for p in sec.findall("p"):
            marks = []
            text = _para_text(p, marks)
            if not marks:
                continue
            for sent in _SENT.split(text):
                rids = {r for group in re.findall(r"\x01([^\x02]*)\x02", sent) for r in group.split()}
                clean = re.sub(r"\x01[^\x02]*\x02", "", sent)
                clean = re.sub(r"\s+", " ", clean).strip()
                for rid in sorted(rids):
                    info = refs.get(rid, {})
                    out.append({"rid": rid, "sentence": clean, "section": title,
                                "cited_pmid": info.get("pmid", ""), "cited_doi": info.get("doi", "")})
    return out


def extract_sections(xml_text):
    """{section title: text} for the main body, plus 'abstract'."""
    root = ET.fromstring(xml_text)
    out = {"abstract": _text(root.find(".//abstract"))}
    for sec in root.iter("sec"):
        paras = " ".join(_text(p) for p in sec.findall("p"))
        if paras:
            out[_text(sec.find("title")) or "untitled"] = paras
    return out


# ------------------------------------------------------------------ batched PMC full text (fast)
def _pmcid(article):
    for t in ("pmcid", "pmc"):
        e = article.find(f".//article-id[@pub-id-type='{t}']")
        if e is not None and e.text:
            digits = re.sub(r"\D", "", e.text)
            if digits:
                return "PMC" + digits
    return None


KEEP_SECTION = re.compile(r"result|discussion|conclusion|finding", re.I)


def compact_article(article):
    """Keep what later tasks need: abstract, results/discussion/conclusion text, citation sentences."""
    xml = ET.tostring(article, encoding="unicode")
    secs = {t: x for t, x in extract_sections(xml).items()
            if x and (t == "abstract" or KEEP_SECTION.search(t))}
    return {"sections": secs, "contexts": extract_citation_contexts(xml)}


def pmc_fulltext_batch(fetcher, pmcids, batch=20, min_body=500):
    """{pmcid: compact record} for papers whose NCBI record has a body. Raw XML is not stored.

    NCBI returns 20 articles per call in under a second; some papers have no body there.
    """
    out = {}

    def fetch(group):
        ids = ",".join(x.replace("PMC", "") for x in group)
        try:
            text = fetcher.get(NCBI + "efetch.fcgi", {"db": "pmc", "retmode": "xml", "id": ids}, store=False)
            return ET.fromstring(text).findall("article") if text else []
        except (RuntimeError, OSError, ET.ParseError, ValueError):   # HTTPError is an OSError
            if len(group) == 1:
                return []                       # one bad id must not stop the run
            arts = []
            for one in group:                   # a bad id in a batch: retry one by one
                arts += fetch([one])
            return arts

    for i in range(0, len(pmcids), batch):
        for art in fetch(pmcids[i:i + batch]):
            body = art.find("body")
            pid = _pmcid(art)
            if pid and body is not None and len("".join(body.itertext())) >= min_body:
                out[pid] = compact_article(art)
    return out
