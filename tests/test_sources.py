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

    def test_splits_before_gene_names(self):
        xml = ("<article><body><sec><title>Intro</title><p>miR-195 is down in breast cancer "
               "<xref ref-type='bibr' rid='B1'>1</xref>. miR-497 is also down <xref ref-type='bibr' rid='B2'>2</xref>."
               "</p></sec></body><back><ref-list/></back></article>")
        got = {c["rid"]: c["sentence"] for c in extract_citation_contexts(xml)}
        self.assertEqual(got["B1"], "miR-195 is down in breast cancer 1.")
        self.assertEqual(got["B2"], "miR-497 is also down 2.")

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


class BatchTest(unittest.TestCase):
    def test_pmc_batch_keeps_only_articles_with_body(self):
        from vakg.sources import pmc_fulltext_batch
        long_p = "Gastric cancer is common " + "x" * 600
        xml = ("<pmc-articleset>"
               f"<article><front><article-id pub-id-type='pmcid'>PMC11</article-id></front><body><sec><title>Results</title><p>{long_p} <xref ref-type='bibr' rid='B1'>1</xref>.</p></sec><sec><title>Methods</title><p>drop me</p></sec></body>"
               "<back><ref-list><ref id='B1'><element-citation><pub-id pub-id-type='pmid'>5</pub-id></element-citation></ref></ref-list></back></article>"
               "<article><front><article-id pub-id-type='pmc'>22</article-id></front></article>"
               "</pmc-articleset>")

        class F:
            def get(self, url, params=None, store=True):
                assert store is False and "11,22" in params["id"]
                return xml
        got = pmc_fulltext_batch(F(), ["PMC11", "PMC22"])
        self.assertEqual(list(got), ["PMC11"])
        self.assertEqual(sorted(got["PMC11"]["sections"]), ["Results"])   # methods dropped
        self.assertEqual(got["PMC11"]["contexts"][0]["cited_pmid"], "5")


class BadIdTest(unittest.TestCase):
    def test_one_bad_id_does_not_stop_the_batch(self):
        import urllib.error
        from vakg.sources import pmc_fulltext_batch
        art = ("<pmc-articleset><article><front><article-id pub-id-type='pmcid'>PMC11</article-id></front>"
               "<body><sec><title>Results</title><p>" + "word " * 200 + "</p></sec></body></article></pmc-articleset>")

        class F:
            def get(self, url, params=None, store=True):
                if "," in params["id"] or params["id"] == "99":
                    raise urllib.error.HTTPError(url, 400, "Bad Request", {}, None)
                return art if params["id"] == "11" else ""
        self.assertEqual(list(pmc_fulltext_batch(F(), ["PMC11", "PMC99"])), ["PMC11"])
