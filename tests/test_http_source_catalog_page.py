from http.client import HTTPConnection
from http.server import HTTPServer
from threading import Thread
from unittest import TestCase
from app import ConverterHandler,ROOT
class HttpSourceCatalogTests(TestCase):
    @classmethod
    def setUpClass(cls):
        s=HTTPServer(("127.0.0.1",0),ConverterHandler);cls.address=s.server_address
        t=Thread(target=s.serve_forever,daemon=True);t.start()
        cls.addClassCleanup(s.server_close);cls.addClassCleanup(t.join);cls.addClassCleanup(s.shutdown)
    def request(self,path):
        c=HTTPConnection(*self.address,timeout=15);self.addCleanup(c.close)
        c.request("GET",path);r=c.getresponse();b=r.read()
        self.assertEqual(r.status,200);self.assertEqual(r.getheader("X-Content-Type-Options"),"nosniff")
        self.assertIn("text/html",r.getheader("Content-Type"));return b
    def test_actual_both_mounts_and_studio_link(self):
        exact=(ROOT/"web/source-catalog.html").read_bytes()
        for prefix in ("","/circuit2vult"):
            self.assertIn(b'href="source-catalog.html"',self.request(prefix+"/"))
            page=self.request(prefix+"/source-catalog.html")
            self.assertEqual(page,exact)
            self.assertIn(b"Registered source case catalog",page)
            self.assertIn(b'href="circuit-studio.html"',page)
            self.assertEqual(page.count(b"<script"),1)
            self.assertIn(b'src="source-catalog-filter.js"',page)
