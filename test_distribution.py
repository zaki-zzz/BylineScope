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

    def call(self,path,obj=None,origin=None,declared_length=None):
        port=self.server.server_port
        conn=http.client.HTTPConnection("127.0.0.1",port,timeout=20)
        try:
            pdf=isinstance(obj,bytes)
            headers={"Origin":origin or "http://127.0.0.1:"+str(port),"X-Study":"1",
                     "Content-Type":"application/pdf" if pdf else "application/json"}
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

    def test_offline_batch(self):
        with patch("records._read",side_effect=AssertionError):
            self.assertTrue(self.ok("/api/screen",{"demo":True})["demo"])
        self.assertEqual(self.call("/api/screen",declared_length=32769)[0],400)
        self.assertEqual(self.call("/api/screen",{"csv":"a"*5000})[0],422)

    def test_versions(self):
        with patch("serve.version_diff.compare",return_value={"state":"partial"}) as compare:
            self.assertEqual(self.ok("/api/versions",{"arxiv":"mock","doi":""})["state"],"partial")
            compare.assert_called_once_with("mock","")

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
