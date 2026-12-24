import unittest

from vakg.sources import extract_citation_contexts, extract_sections, parse_pubmed_xml

PUBMED = """<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>111</PMID><Article>
<Journal><JournalIssue><PubDate><Year>2019</Year></PubDate></JournalIssue></Journal>
<ArticleTitle>miR-1 in <i>gastric</i> cancer</ArticleTitle>
<Abstract><AbstractText Label="A">Part one.</AbstractText><AbstractText>Part two.</AbstractText></Abstract>
<PublicationTypeList><PublicationType>Retracted Publication</PublicationType></PublicationTypeList></Article>
<CommentsCorrectionsList><CommentsCorrections RefType="RetractionIn"><PMID>222</PMID></CommentsCorrections>
<CommentsCorrections RefType="Cites"><PMID>5</PMID></CommentsCorrections></CommentsCorrectionsList></MedlineCitation>
<PubmedData><History><PubMedPubDate PubStatus="pubmed"><Year>2019</Year><Month>3</Month><Day>7</Day></PubMedPubDate></History>
<ArticleIdList><ArticleId IdType="doi">10.1/ABC</ArticleId><ArticleId IdType="pmc">PMC9</ArticleId></ArticleIdList></PubmedData>
</PubmedArticle></PubmedArticleSet>"""

JATS = """<article><front><abstract><p>Abstract text.</p></abstract></front><body>
<sec><title>Introduction</title>
<p>Gastric cancer is common <xref ref-type="bibr" rid="B1">1</xref>. Prior work showed X <xref ref-type="bibr" rid="B2 B3">2-3</xref>. No citation here.</p>
</sec><sec><title>Results</title><p>We found Y.</p></sec></body>
<back><ref-list>
<ref id="B1"><element-citation><pub-id pub-id-type="pmid">101</pub-id></element-citation></ref>
<ref id="B2"><element-citation><pub-id pub-id-type="doi">10.1/Two</pub-id></element-citation></ref>
<ref id="B3"><element-citation></element-citation></ref></ref-list></back></article>"""


class SourcesTest(unittest.TestCase):
    def test_pubmed(self):
        (r,) = parse_pubmed_xml(PUBMED)
        self.assertEqual((r["pmid"], r["doi"], r["pmcid"]), ("111", "10.1/abc", "PMC9"))
        self.assertEqual(r["title"], "miR-1 in gastric cancer")
        self.assertEqual(r["abstract"], "Part one. Part two.")
        self.assertEqual(r["published"], "2019-03-07")
        self.assertEqual(r["links"], [("RetractionIn", "222")])
        self.assertIn("Retracted Publication", r["pub_types"])

    def test_citation_contexts(self):
        got = extract_citation_contexts(JATS)
        by_rid = {c["rid"]: c for c in got}
        self.assertEqual(sorted(by_rid), ["B1", "B2", "B3"])
        self.assertEqual(by_rid["B1"]["sentence"], "Gastric cancer is common 1.")
        self.assertEqual(by_rid["B1"]["cited_pmid"], "101")
        self.assertEqual(by_rid["B2"]["cited_doi"], "10.1/two")
        self.assertEqual(by_rid["B2"]["sentence"], "Prior work showed X 2-3.")
        self.assertEqual(by_rid["B3"]["cited_pmid"], "")
        self.assertEqual(by_rid["B1"]["section"], "Introduction")

    def test_sections(self):
        s = extract_sections(JATS)
        self.assertEqual(s["abstract"], "Abstract text.")
        self.assertEqual(s["Results"], "We found Y.")


if __name__ == "__main__":
    unittest.main()


class FetcherTest(unittest.TestCase):
    def test_cache_and_not_found(self):
        import tempfile
        from vakg.sources import Fetcher
        with tempfile.TemporaryDirectory() as tmp:
            f = Fetcher(tmp, min_interval=0)
            import urllib.request
            calls = []

            class Resp:
                def read(self):
                    return b"hello"
            orig = urllib.request.urlopen
            urllib.request.urlopen = lambda req, timeout=0: (calls.append(1), Resp())[1]
            try:
                self.assertEqual(f.get("https://example.org/a", {"x": 1}), "hello")
                self.assertEqual(f.get("https://example.org/a", {"x": 1}), "hello")
            finally:
                urllib.request.urlopen = orig
            self.assertEqual(len(calls), 1)
