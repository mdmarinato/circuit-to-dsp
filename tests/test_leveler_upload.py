"""Leveler dispatch must not leak into the single-detector compressor profile."""
import hashlib
import json
from http.client import HTTPConnection
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
import unittest
from unittest.mock import patch

from app import ConverterHandler

FIXTURES=Path(__file__).resolve().parents[1]/"fixtures/factory"


class LevelerUpload(unittest.TestCase):
    def test_leveler_profile_changes_with_reservoir_time_and_rejects_short(self):
        server=HTTPServer(("127.0.0.1",0),ConverterHandler)
        worker=Thread(target=server.serve_forever,daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(worker.join)
        self.addCleanup(server.shutdown)

        def post(source):
            conn=HTTPConnection(*server.server_address,timeout=10)
            try:
                with patch("app.subprocess.run",side_effect=AssertionError("No uploaded deck execution")):
                    conn.request("POST","/circuit-graph",source,{"Content-Type":"text/plain"})
                    response=conn.getresponse()
                    return response.status,response.read()
            finally:
                conn.close()

        deck=(FIXTURES/"two-reservoir-leveler.cir").read_bytes()
        cases=[]
        for source in (deck,deck.replace(b"650k",b"1meg")):
            status,body=post(source)
            self.assertEqual(status,200,body)
            record=json.loads(body)
            self.assertEqual(record["kind"],"generated_leveler")
            self.assertEqual(record["source_sha256"],hashlib.sha256(source).hexdigest())
            cases.append(record)
        self.assertEqual(cases[0]["dry_wav_sha256"],cases[1]["dry_wav_sha256"])
        self.assertNotEqual(cases[0]["wav_sha256"],cases[1]["wav_sha256"])
        self.assertNotEqual(cases[0]["c_sha256"],cases[1]["c_sha256"])
        native=(FIXTURES.parent/"kicad"/"two_reservoir_leveler-export.cir").read_bytes()
        status,body=post(native)
        self.assertEqual(status,200,body)
        exported=json.loads(body)
        self.assertEqual(exported["source_sha256"],hashlib.sha256(native).hexdigest())
        self.assertEqual(exported["kind"],"generated_leveler")
        self.assertNotIn("native_topology",exported)
        for key in ("c_source","c_sha256","wav_sha256","dry_wav_sha256"):
            self.assertEqual(exported[key],cases[0][key])
        for invalid in (native.replace(b".end",b".tran 1u 10m\n.end"),
                        native.replace(b"R2 rect fast",b"R2 rect slow")):
            status,body=post(invalid)
            self.assertEqual(status,422,body)
            self.assertIn(b"Unsupported two-reservoir leveler",body)
        status,body=post(deck.replace(b"Rslow rect slow",b"Rslow fast slow"))
        self.assertEqual(status,422,body)
        self.assertIn(b"Unsupported two-reservoir leveler",body)
        status,body=post((FIXTURES/"feedforward-compressor.cir").read_bytes())
        self.assertEqual(status,200,body)
        self.assertEqual(json.loads(body)["kind"],"generated_compressor")
