from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
from unittest import TestCase
from unittest.mock import patch
from app import ConverterHandler

ASSETS=("ideal-balanced-coupling.html","ideal-balanced-coupling.js","ideal-balanced-coupling-kernels.js",
        "ideal-balanced-coupling-runtime.js","ideal-balanced-coupling-csv.js","scoped-signal-csv.js")
ROOT=Path(__file__).resolve().parents[1]

class HttpIdealBalancedCouplingTest(TestCase):
    @classmethod
    def setUpClass(cls):
        s=HTTPServer(("127.0.0.1",0),ConverterHandler);cls.addClassCleanup(s.server_close);cls.address=s.server_address
        t=Thread(target=s.serve_forever,daemon=True);t.start();cls.addClassCleanup(t.join);cls.addClassCleanup(s.shutdown)
    def request(self,path,status):
        c=HTTPConnection(*self.address,timeout=15);self.addCleanup(c.close);c.request("GET",path)
        r=c.getresponse();body=r.read()
        self.assertEqual(r.status,status);self.assertEqual(r.getheader("X-Content-Type-Options"),"nosniff")
        return r.headers,body
    def test_both_mounts_exact(self):
        for prefix in ("","/circuit2vult"):
            for n in ASSETS:
                h,b=self.request(prefix+"/"+n,200)
                self.assertEqual(b,(ROOT/"web"/n).read_bytes())
                self.assertIn("html"if n.endswith(".html")else"javascript",h["Content-Type"])
            _,b=self.request(prefix+"/ideal-balanced-coupling.html",200)
            self.assertIn(b"Not the complete circuit",b)
            self.assertIn(b"No recording, audio device or upload",b)
    def test_pinned_assets_refuse_tamper(self):
        original=Path.read_bytes
        def changed(path):return b"changed"if path.name in ASSETS else original(path)
        with patch.object(Path,"read_bytes",changed):
            for n in ASSETS:
                _,b=self.request("/"+n,503)
                self.assertIn(b"evidence is unavailable",b)

    def test_source_only_download(self):
        for prefix in ("","/circuit2vult"):
            h,b=self.request(prefix+"/ideal-balanced-coupling-source.zip",200)
            self.assertEqual(h["Content-Disposition"],'attachment; filename="ideal-balanced-coupling-source.zip"')
            self.assertEqual(b,(ROOT/"web/ideal-balanced-coupling-source.zip").read_bytes())
        original=Path.read_bytes
        with patch.object(Path,"read_bytes",lambda p:b"changed" if p.name=="ideal-balanced-coupling-source.zip" else original(p)):
            self.request("/ideal-balanced-coupling-source.zip",503)
