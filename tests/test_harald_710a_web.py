"""Verify the exact offline joint reference and both HTTP mounts."""
from http.client import HTTPConnection
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
from unittest import TestCase

from app import ConverterHandler
from scripts.build_harald_710a import build
from scripts.check_harald_710a_studio import check

ROOT=Path(__file__).resolve().parents[1]


class Harald710AWebTests(TestCase):
    def test_generated_callback_and_independent_reference(self):
        self.assertEqual((ROOT/"web/harald-710a-model.js").read_text(),build())
        r=check([(1,10),(5,6)])
        self.assertEqual(r["output_values"],260)
        self.assertLess(r["max_error_v"],1e-7)
        self.assertEqual(r["physical_fidelity"],"not_run")

    def test_both_http_mounts_serve_exact_assets(self):
        server=HTTPServer(("127.0.0.1",0),ConverterHandler)
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            for mount in ("","/circuit2vult"):
                for filename,mime in (("harald-710a.html","text/html"),
                                      ("harald-710a-model.js","text/javascript"),
                                      ("circuit-studio.html","text/html")):
                    c=HTTPConnection(*server.server_address,timeout=5)
                    c.request("GET",f"{mount}/{filename}")
                    response=c.getresponse();data=response.read();c.close()
                    self.assertEqual(response.status,200)
                    self.assertIn(mime,response.getheader("Content-Type"))
                    self.assertEqual(data,(ROOT/"web"/filename).read_bytes())
        finally:
            server.shutdown();server.server_close();t.join()
