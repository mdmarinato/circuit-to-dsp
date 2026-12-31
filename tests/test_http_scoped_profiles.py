import io
import json
from http.client import HTTPConnection
from http.server import HTTPServer
from threading import Thread
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile
from app import ConverterHandler


class HttpScopedProfilesTests(TestCase):
    @classmethod
    def setUpClass(cls):
        server=HTTPServer(("127.0.0.1",0),ConverterHandler)
        cls.addClassCleanup(server.server_close)
        cls.address=server.server_address
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        cls.addClassCleanup(t.join);cls.addClassCleanup(server.shutdown)

    def request(self,path,status):
        conn=HTTPConnection(*self.address,timeout=15);self.addCleanup(conn.close)
        conn.request("GET",path);r=conn.getresponse();body=r.read()
        self.assertEqual(r.status,status)
        self.assertEqual(r.getheader("X-Content-Type-Options"),"nosniff")
        return r.headers,body

    def test_root_and_prefixed_metadata_and_source_download_no_compiler(self):
        with patch("scripts.export_scoped_adder.native_executable",side_effect=AssertionError("Compile not permitted")):
            results=[]
            for prefix in ("","/circuit2vult"):
                _,data=self.request(prefix+"/studio/scoped-profiles",200)
                profiles=json.loads(data)
                self.assertEqual(len(profiles),6)
                self.assertTrue(all(not v["whole_circuit_DSP_qualified"] for v in profiles))
                identifier=profiles[0]["id"]
                h,body=self.request(prefix+"/studio/scoped-profiles/"+identifier+"/source.zip",200)
                self.assertEqual(h["Content-Type"],"application/zip")
                self.assertEqual(h["Content-Disposition"],f'attachment; filename="{identifier}-source.zip"')
                with ZipFile(io.BytesIO(body)) as z:
                    m=json.loads(z.read("manifest.json"))
                    self.assertFalse(m["archive_contains_executable"])
                    self.assertEqual(m["id"],identifier)
                results.append((data,body))
            self.assertEqual(results[0],results[1])

    def test_invalid_paths_and_fail_closed_evidence(self):
        for suffix in ("not-a-profile/source.zip","../source.zip","adder-12-470-5600-100000/host",
                       "adder-12-470-5600-100000/source.zip?file=../../app.py"):
            self.request("/studio/scoped-profiles/"+suffix,404)
        with patch("scripts.export_scoped_adder_source.profiles",side_effect=ValueError("private internal detail")):
            _,b=self.request("/studio/scoped-profiles",503)
            self.assertNotIn(b"private",b)
        with patch("scripts.export_scoped_adder_source.archive",side_effect=ValueError("private internal detail")):
            _,b=self.request("/studio/scoped-profiles/adder-12-470-5600-100000/source.zip",503)
            self.assertNotIn(b"private",b)

    def test_page_and_script_at_both_mounts(self):
        for prefix in ("","/circuit2vult"):
            _,page=self.request(prefix+"/scoped-adder.html",200)
            self.assertIn(b"Reference only",page)
            self.assertIn(b"source-only ZIP",page)
            _,script=self.request(prefix+"/scoped-adder.js",200)
            self.assertIn(b"Unexpected reference scope",script)
            self.assertIn(b"Run local numerical test",page)
            for filename in ("scoped-adder-kernels.js","scoped-adder-runtime.js"):
                header,body=self.request(prefix+"/"+filename,200)
                self.assertIn(b"scopedAdder",body)
                self.assertIn("javascript",header["Content-Type"])
