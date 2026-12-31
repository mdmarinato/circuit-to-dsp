from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
from unittest import TestCase
from unittest.mock import patch
from app import ConverterHandler

class HttpScopedAttenuverterTests(TestCase):
    @classmethod
    def setUpClass(cls):
        server=HTTPServer(("127.0.0.1",0),ConverterHandler);cls.addClassCleanup(server.server_close)
        cls.address=server.server_address
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        cls.addClassCleanup(t.join);cls.addClassCleanup(server.shutdown)
    def request(self,path,status):
        conn=HTTPConnection(*self.address,timeout=15);self.addCleanup(conn.close)
        conn.request("GET",path);r=conn.getresponse();body=r.read();self.assertEqual(r.status,status)
        self.assertEqual(r.getheader("X-Content-Type-Options"),"nosniff");return r.headers,body
    def test_page_inventory_and_zip_both_mounts(self):
        for mount in ("","/circuit2vult"):
            _,page=self.request(mount+"/scoped-attenuverter.html",200)
            self.assertIn(b"AC-deviation reference only",page)
            self.assertIn(b"Run local numerical example",page)
            for name in ("scoped-attenuverter-kernels.js","scoped-attenuverter-runtime.js","scoped-signal-csv.js","scoped-attenuverter-runtime-evidence.js"):
                h,_=self.request(mount+"/"+name,200);self.assertIn("javascript",h["Content-Type"])
            _,script=self.request(mount+"/scoped-attenuverter.js",200);self.assertIn(b"Idle-only",script)
            _,data=self.request(mount+"/scoped-attenuverter-data.js",200);self.assertIn(b"scopedAttenuverterDownloads",data)
            h,z=self.request(mount+"/scoped-attenuverter-sources.zip",200)
            self.assertEqual(h["Content-Disposition"],'attachment; filename="scoped-attenuverter-sources.zip"')
            self.assertEqual(sha256(z).hexdigest(),"0f06435386b2880e1865f6bfdbf314234209fac83fa25893edef4beabd3346f4")
    def test_tampered_asset_refused_without_compiler(self):
        original=Path.read_bytes
        def changed(path):
            if path.name in ("scoped-attenuverter-data.js","scoped-attenuverter-sources.zip","scoped-attenuverter-kernels.js","scoped-attenuverter-runtime.js","scoped-signal-csv.js","scoped-attenuverter-runtime-evidence.js"):return b"changed"
            return original(path)
        with patch.object(Path,"read_bytes",changed):
            for name in ("scoped-attenuverter-data.js","scoped-attenuverter-sources.zip","scoped-attenuverter-kernels.js","scoped-attenuverter-runtime.js","scoped-signal-csv.js","scoped-attenuverter-runtime-evidence.js"):
                _,data=self.request("/"+name,503);self.assertIn(b"evidence is unavailable",data)
