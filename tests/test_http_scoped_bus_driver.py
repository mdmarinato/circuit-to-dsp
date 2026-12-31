from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
from unittest import TestCase
from unittest.mock import patch
from app import ConverterHandler
class HttpScopedBusDriverTests(TestCase):
    @classmethod
    def setUpClass(cls):
        s=HTTPServer(("127.0.0.1",0),ConverterHandler);cls.addClassCleanup(s.server_close);cls.address=s.server_address
        t=Thread(target=s.serve_forever,daemon=True);t.start();cls.addClassCleanup(t.join);cls.addClassCleanup(s.shutdown)
    def request(self,path,status):
        c=HTTPConnection(*self.address,timeout=15);self.addCleanup(c.close);c.request("GET",path)
        r=c.getresponse();body=r.read();self.assertEqual(r.status,status);self.assertEqual(r.getheader("X-Content-Type-Options"),"nosniff")
        return r.headers,body
    def test_actual_both_mounts(self):
        for prefix in ("","/circuit2vult"):
            _,page=self.request(prefix+"/scoped-bus-driver.html",200);self.assertIn(b"Power remains refused",page);self.assertIn(b"Run local numerical example",page)
            for name in ("scoped-bus-driver-kernels.js","scoped-bus-driver-runtime.js","scoped-bus-driver-runtime-evidence.js","scoped-signal-csv.js"):
                h,_=self.request(prefix+"/"+name,200);self.assertIn("javascript",h["Content-Type"])
            _,js=self.request(prefix+"/scoped-bus-driver.js",200);self.assertIn(b"Idle-only",js)
            _,data=self.request(prefix+"/scoped-bus-driver-data.js",200);self.assertIn(b"scopedBusDriverDownloads",data)
            h,z=self.request(prefix+"/scoped-bus-driver-sources.zip",200)
            self.assertEqual(h["Content-Disposition"],'attachment; filename="scoped-bus-driver-sources.zip"')
            self.assertEqual(sha256(z).hexdigest(),"239900d0ce0a3dd671d132d613ad12e99a59b922e889f724a7f1822e038de681")
    def test_tamper_refusal(self):
        original=Path.read_bytes
        def changed(path):return b"changed" if path.name in ("scoped-bus-driver-data.js","scoped-bus-driver-sources.zip","scoped-bus-driver-kernels.js","scoped-bus-driver-runtime.js","scoped-bus-driver-runtime-evidence.js","scoped-signal-csv.js") else original(path)
        with patch.object(Path,"read_bytes",changed):
            for name in ("scoped-bus-driver-data.js","scoped-bus-driver-sources.zip","scoped-bus-driver-kernels.js","scoped-bus-driver-runtime.js","scoped-bus-driver-runtime-evidence.js","scoped-signal-csv.js"):
                _,data=self.request("/"+name,503);self.assertIn(b"evidence is unavailable",data)
