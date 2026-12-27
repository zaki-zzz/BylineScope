"""Exercise the actual loopback server using synthetic data and local PDFs."""
import base64
import hashlib
import http.client
import io
import json
import re
import shutil
import threading
import unittest
import zipfile
from unittest.mock import patch

import demo_paper
import recheck
import serve


class DownloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=serve.ThreadingHTTPServer(("127.0.0.1",0),serve.Site)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def call(self,path,obj=None,origin=None,declared_length=None,page=None):
        port=self.server.server_port
        conn=http.client.HTTPConnection("127.0.0.1",port,timeout=20)
        try:
            pdf=isinstance(obj,bytes)
            headers={"Origin":origin or "http://127.0.0.1:"+str(port),"X-Study":"1",
                     "Content-Type":"application/pdf" if pdf else "application/json"}
            if page is not None:
                headers["X-Page"]=str(page)
            if declared_length is not None:
                # The handler rejects a declared oversize body before reading it.
                # Sending it anyway races an intentional socket close on Windows.
                headers["Content-Length"]=str(declared_length)
                conn.request("POST",path,headers=headers)
            elif obj is None:
                conn.request("GET",path,headers=headers)
            else:
                conn.request("POST",path,obj if pdf else json.dumps(obj),headers)
            r=conn.getresponse()
            return r.status,r.read()
        finally:
            conn.close()

    def ok(self,path,obj):
        code,raw=self.call(path,obj)
        self.assertEqual(code,200,raw[:180])
        return json.loads(raw)

    def test_completed_response_allows_immediate_next_post(self):
        # Hold the first handler just after the client receives the full body.
        sent, resume, done = (threading.Event() for _ in range(3))
        send = serve.Site.send

        def paused(site, *args, **kwargs):
            send(site,*args,**kwargs)
            if site.path=="/api/providers" and not sent.is_set():
                sent.set()
                resume.wait(5)
                done.set()

        with patch.object(serve.Site, "send", paused):
            try:
                self.ok("/api/providers",{"action":"status"})
                self.assertTrue(sent.wait(3))
                self.ok("/api/providers",{"action":"status"})
            finally:
                resume.set()
                self.assertTrue(done.wait(3))

    def test_busy_post_still_refused_and_errors_release_slot(self):
        with serve.work:
            self.assertEqual(self.call("/api/providers",{"action":"status"})[0],429)
        self.assertEqual(self.call("/api/providers",{"action":"invalid"})[0],422)
        self.ok("/api/providers",{"action":"status"})

    def test_volatile_providers(self):
        import provider_settings
        with patch.object(provider_settings,"_current",("","")):
            data = dict(action="apply",openalex="syntheticTestKey-123",crossref="lab@example.invalid")
            self.assertEqual(self.call("/api/providers",data,origin="https://example.invalid")[0],403)
            self.assertEqual(self.call("/api/providers")[0],404)
            code,raw = self.call("/api/providers",data)
            self.assertEqual(code,200)
            self.assertEqual(json.loads(raw),dict(openalex=True,crossref=True))
            code,raw = self.call("/api/providers",dict(data,crossref="invalid"))
            self.assertEqual(code,422)
            self.assertNotIn(data["openalex"].encode(),raw)
            self.assertEqual(json.loads(self.call("/api/providers",{"action":"clear"})[1]),
                             dict(openalex=False,crossref=False))

    def test_entry_page(self):
        status,page=self.call("/")
        self.assertEqual(status,200)
        for name in re.findall(r'(?:src|href)="([^"]+)"',page.decode()):
            self.assertNotIn("://",name)
            self.assertEqual(self.call("/"+name)[0],200,name)

    def test_private_files(self):
        for path in ["/serve.py","/report.json","/.faculty-source/index.csv","/README.txt"]:
            self.assertEqual(self.call(path)[0],404)

    def test_cross_origin(self):
        self.assertEqual(self.call("/api/screen",{"demo":True},"https://example.invalid")[0],403)

    def test_rejected_headers_return_status_while_small_body_is_in_flight(self):
        # Exercise the request and response on real loopback sockets.
        for _ in range(12):
            self.assertEqual(self.call("/api/figure-page",b"%PDF-example",page=0)[0],422)
            self.assertEqual(self.call("/api/extract",{"file":"wrong type"})[0],403)
            self.assertEqual(self.call("/api/blind",{"action":"preview"},"https://example.invalid")[0],403)

    def test_semantic_is_opt_in(self):
        path="/api/semantic"
        doc={"schema":"paragraphs/1","left":["湖水"],"right":["lake"]}
        self.assertEqual(self.call(path,doc,origin="https://example.invalid")[0],403)
        self.assertEqual(self.call(path,b"wrong type")[0],403)
        self.assertEqual(self.call(path,doc,declared_length=4194305)[0],400)
        self.assertEqual(self.call(path,doc)[0],503)
        with patch.object(self.server,"semantic_dir","private-model-dir",create=True):
            self.assertEqual(self.call(path,{"schema":"other"})[0],422)
            with patch("semantic_pairs.score",return_value={"pairs":[]}) as score:
                self.assertEqual(self.ok(path,doc),{"pairs":[]})
                score.assert_called_once_with(doc,"private-model-dir")
                score.side_effect=RuntimeError("private-model-dir")
                status,raw=self.call(path,doc)
                self.assertEqual(status,503)
                self.assertNotIn(b"private-model-dir",raw)
        self.assertEqual(self.call(path,doc)[0],503)

    def test_figure_post_checks_page_origin_and_type(self):
        path="/api/figure-page"
        raw=b"%PDF-example"
        with patch("figure_page.render",return_value={"page":2}) as render:
            for invalid in [None,0,161,"+1","1.0","1,2","0001"]:
                self.assertEqual(self.call(path,raw,page=invalid)[0],422)
            self.assertEqual(self.call(path,raw,origin="https://example.invalid",page=2)[0],403)
            self.assertEqual(self.call(path,{"raw":"text"},page=2)[0],403)
            self.assertEqual(self.call(path,raw,declared_length=24*1024*1024+1,page=2)[0],400)
            render.assert_not_called()
            self.assertEqual(json.loads(self.call(path,raw,page=2)[1]),{"page":2})
            render.assert_called_once_with(raw,2)
            render.side_effect=RuntimeError("not installed")
            self.assertEqual(self.call(path,raw,page=2)[0],503)
            render.side_effect=ValueError("out of range")
            self.assertEqual(self.call(path,raw,page=2)[0],422)

    @unittest.skipUnless(shutil.which("pdftoppm"), "Poppler required")
    def test_selected_page_post(self):
        pdf=demo_paper.build()
        code,data=self.call("/api/figure-page",pdf,page=1)
        self.assertEqual(code,200)
        response=json.loads(data)
        self.assertEqual(response["page"],1)
        self.assertEqual(response["sha256"],hashlib.sha256(pdf).hexdigest())
        self.assertTrue(response["image"].startswith("data:image/png;base64,"))
        self.assertNotIn("key",response)
        self.assertEqual(self.call("/api/figure-page",pdf,page=149)[0],422)

    def test_offline_batch(self):
        with patch("records._read",side_effect=AssertionError):
            self.assertTrue(self.ok("/api/screen",{"demo":True})["demo"])
        self.assertEqual(self.call("/api/screen",declared_length=32769)[0],400)
        self.assertEqual(self.call("/api/screen",{"csv":"a"*5000})[0],422)

    def test_versions(self):
        with patch("serve.version_diff.compare",return_value={"state":"partial"}) as compare:
            self.assertEqual(self.ok("/api/versions",{"arxiv":"mock","doi":""})["state"],"partial")
            compare.assert_called_once_with("mock","")

    def test_reference_and_artifact_demos_are_self_contained(self):
        with patch("records._read",side_effect=AssertionError), patch("artifact_check._fetch", side_effect=AssertionError):
            refs=self.ok("/api/references",{"demo":True})
            self.assertEqual(refs["summary"]["total"],5)
            self.assertEqual(refs["summary"]["requests"],0)
            self.assertEqual(self.ok("/api/artifact",{"demo":True})["days"],7)
            self.assertEqual(self.call("/api/references",{"rows":[{}]*13})[0],422)
            self.assertEqual(self.call("/api/artifact",{"url":"http://example.invalid"})[0],422)

    def test_cv_route_is_local_and_transient(self):
        with patch("serve.recheck.text_pages",return_value=([["References","A"],["B"]],True)), \
             patch("serve.evidence_pdf.parse",side_effect=AssertionError),patch("records._read",side_effect=AssertionError):
            r=self.ok("/api/extract",b"%PDF-1.4")
            self.assertEqual(r["pages"],["References\nA","B"])
            self.assertTrue(r["truncated"])
            self.assertNotIn("key",r)
            self.assertEqual(self.call("/api/extract",b"test","https://example.invalid")[0],403)
            self.assertEqual(self.call("/api/extract",{"file":"x.pdf"})[0],403)

    @unittest.skipUnless(shutil.which("pdftotext"), "Install Poppler for PDF text")
    def test_cv_and_bibliography_fixture(self):
        lines=["Selected Publications","[1] Imaginary calendar study. 10.0000/demo First author",
               "References","[1] A. Demo. 2020. Paper planes. 10.0000/clocks.","[2] A short note.","Appendix"]
        pdf=demo_paper._page([(11,32,600-25*i,text) for i,text in enumerate(lines)])
        r=self.ok("/api/extract",pdf)
        self.assertEqual(r["sha256"],hashlib.sha256(pdf).hexdigest())
        self.assertIn("[2] A short note.",r["pages"][0])
        self.assertFalse(r["truncated"])

    @unittest.skipUnless(shutil.which("pdftotext"), "Install Poppler for table tests")
    def test_offline_replay(self):
        status,pdf=self.call("/example.pdf")
        self.assertEqual((status,pdf),(200,demo_paper.build()))
        doc=self.ok("/api/pdf",pdf)
        req={"key":doc["key"],"value":"4.8","page":1}
        data=self.ok("/api/target",req)
        self.assertFalse(data["model_called"])
        self.assertEqual(data["result"]["status"],"outside")
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(data["archive"]))) as z:
            r=json.loads(z.read("receipt.json"))
            self.assertTrue(recheck.verify(r,pdf))
        self.assertEqual(self.call("/api/target",dict(req,engine="codex"))[0],422)
        self.ok("/api/audit",{"action":"forget","key":doc["key"]})
        self.assertEqual(self.call("/api/target",req)[0],422)

    @unittest.skipUnless(shutil.which("pdftoppm"), "Install Poppler for page rendering")
    def test_front_page(self):
        pdf=demo_paper.build()
        r=self.ok("/api/front-local",pdf)
        self.assertEqual(r["sha256"],hashlib.sha256(pdf).hexdigest())
        self.assertNotIn("fixture@example",str(r))
