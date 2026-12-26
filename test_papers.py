"""Network-free metadata lookup tests."""
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import papers


def page(base="2104.07012", version="v2", pdf="2104.07012"):
    return f"""<meta name="citation_arxiv_id" content="{base}">
    <meta property="og:url" content="https://arxiv.org/abs/{base}{version}">
    <meta name="citation_date" content="2021/04/14">
    <meta name="citation_author" content="A. Smith">
    <meta name="citation_author" content="张三">
    <meta name="citation_title" content=" A &amp; B  ">
    <meta name="citation_pdf_url" content="https://arxiv.org/pdf/{pdf}">""".encode()


def article(**updates):
    meta=dict(DOI="10.1111/A.7",title=["计算机研究"],author=[{"name":"研究所"},{"family":"Li","given":"Liang"}],
              published={"date-parts":[[2025,4,1]]},type="journal-article")
    return json.dumps(dict(status="ok",message={**meta,**updates})).encode()


class PaperLookup(unittest.TestCase):
    def test_legacy_acl_document_case(self):
        doi="10.18653/v1/D19-1410"
        with patch.object(papers,"_read",return_value=article(DOI=doi)):
            self.assertEqual(papers.lookup(doi.lower())["pdf_url"],"https://aclanthology.org/D19-1410.pdf")
        with patch.object(papers,"_read",return_value=article(DOI="10.1111/v1/D19-1410")):
            self.assertEqual(papers.lookup("10.1111/v1/D19-1410")["pdf_url"],"")

    def test_doi_formats(self):
        for key in ["10.1111/a.7","doi: 10.1111/A.7","https://doi.org/10.1111/a.7?x=2#title",
                    "http://dx.doi.org/10.1111%2Fa.7"]:
            with patch.object(papers,"_read",return_value=article()) as read:
                row=papers.lookup(key)
                read.assert_called_once_with("https://api.crossref.org/works/10.1111/a.7")
                self.assertEqual((row["state"],row["year"],row["title"]),("ok","2025","计算机研究"))
                self.assertEqual(row["authors"],["研究所","Liang Li"])
                self.assertEqual(row["paper_url"],"https://doi.org/10.1111/a.7")
                self.assertEqual(row["key"],"")

    def test_arxiv_versions(self):
        for key in ["2104.07012","arXiv:2104.07012v2","https://arxiv.org/abs/2104.07012v2",
                    "https://arxiv.org/pdf/2104.07012v2.pdf#page=3","10.48550/arXiv.2104.07012"]:
            with patch.object(papers,"_read",return_value=page()) as read:
                row=papers.lookup(key)
                read.assert_called_once()
                self.assertEqual(row["state"],"ok")
                self.assertEqual(row["title"],"A & B")
                self.assertEqual(row["authors"],["A. Smith","张三"])
                self.assertEqual(row["arxiv"],"2104.07012v2")
                self.assertEqual(row["pdf_url"],"https://arxiv.org/pdf/2104.07012v2")

    def test_preprint_before_2007(self):
        for raw,base in [("arxiv:cond-mat/0207270v1","cond-mat/0207270"),
                         ("math.GT/0309136","math/0309136"),("cs/0601001","cs/0601001")]:
            with patch.object(papers,"_read",return_value=page(base,"v1",base)):
                row=papers.lookup(raw)
                self.assertEqual(row["arxiv"],base+"v1")
                self.assertEqual(row["pdf_url"],"https://arxiv.org/pdf/"+base+"v1")

    def test_mismatch(self):
        for raw,body in [
            ("10.1111/a.7",article(DOI="10.1111/a.8")),
            ("10.1111/a.7",article(title=[])),
            ("2104.07012v1",page()),
            ("2104.07012",page(base="2104.07013")),
            ("2104.07012",page()+page()),
            ("2104.07012",b"<html>Unavailable</html>")]:
            with patch.object(papers,"_read",return_value=body):
                row=papers.lookup(raw)
                self.assertEqual(row["state"],"link_only")
                self.assertEqual(row["reason"],"unconfirmed")
                self.assertFalse(row["title"] or row["pdf_url"] or row["authors"])

    def test_pdf_only_if_matched(self):
        with patch.object(papers,"_read",return_value=page(pdf="2104.07013")):
            self.assertEqual(papers.lookup("2104.07012")["pdf_url"],"")
        good="https://ojs.aaai.org/index.php/AAAI/article/download/111/222"
        entries=[{"URL":s, "content-type":"application/pdf"} for s in ("https://evil.invalid/paper.pdf",good)]
        with patch.object(papers,"_read",return_value=article(link=entries)):
            self.assertEqual(papers.lookup("10.1111/a.7")["pdf_url"],good)

    def test_invalid_before_fetch(self):
        with patch.object(papers,"_read",side_effect=AssertionError("untrusted input reached network")):
            for raw in [None,[],""," " * 513,"not a doi","https://doi.org@other.invalid/10.1111/a.7",
                        "https://arxiv.org.example.com/abs/2104.07012","doi:2104.07012",
                        "https://doi.org/10.1111/%2E%2E/a","arxiv:10.1111/a.7","10.1111/a\nb",
                        "arxiv:2104.0701","2104.00000","2113.07012","2111.07012v0","cs/2312001",
                        "0703.1234","1412.12345","https://arxiv.org/abs/2104.07012.pdf"]:
                with self.subTest(raw=raw),self.assertRaises(ValueError):
                    papers.lookup(raw)

    def test_network_or_index_failure(self):
        for exc,reason in [(TimeoutError(),"network"),(HTTPError("",404,"",{},None),"not-indexed")]:
            with patch.object(papers,"_read",side_effect=exc):
                row=papers.lookup("10.1111/a.7")
                self.assertEqual(row["state"],"link_only")
                self.assertEqual(row["reason"],reason)
                self.assertEqual(row["paper_url"],"https://doi.org/10.1111/a.7")
                self.assertEqual(row["pdf_url"],"")


if __name__=="__main__":
    unittest.main()
