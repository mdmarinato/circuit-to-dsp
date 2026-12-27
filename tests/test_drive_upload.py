"""Protect the new custom diode path and the existing built-in graph path."""

import base64
import hashlib
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from pathlib import Path
from threading import Thread
import unittest
from unittest.mock import patch

from app import ConverterHandler

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = (ROOT/"fixtures/factory/antiparallel-drive.cir").read_bytes()


class DriveUpload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = HTTPServer(("127.0.0.1",0),ConverterHandler)
        cls.addClassCleanup(server.server_close)
        cls.address = server.server_address
        thread = Thread(target=server.serve_forever,daemon=True)
        thread.start()
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(server.shutdown)

    def upload(self, data):
        connection = HTTPConnection(*self.address,timeout=10)
        try:
            with patch("app.subprocess.run",side_effect=AssertionError("No uploaded deck execution.")):
                connection.request("POST","/circuit-graph",data,{"Content-Type":"text/plain"})
                response = connection.getresponse()
                return response.status,response.read()
        finally:
            connection.close()

    def test_model_parameter_changes_propagate_to_record_and_output(self):
        records=[]
        for data in (FIXTURE,FIXTURE.replace(b"N=1.8",b"N=1.2")):
            status,body=self.upload(data)
            self.assertEqual(status,200,body)
            model=json.loads(body)
            self.assertEqual(model["kind"],"generated_drive")
            self.assertEqual(model["source_sha256"],hashlib.sha256(data).hexdigest())
            self.assertEqual(model["wav_sha256"],hashlib.sha256(base64.b64decode(model["wav"])).hexdigest())
            records.append(model)
        base,variant=records
        self.assertEqual(base["dry_wav_sha256"],variant["dry_wav_sha256"])
        self.assertNotEqual(base["wav_sha256"],variant["wav_sha256"])
        self.assertNotEqual(base["c_sha256"],variant["c_sha256"])

    def test_custom_unsupported_model_and_existing_builtin_model_remain_distinct(self):
        status,body=self.upload(FIXTURE.replace(b"N=1.8",b"N=1.8 TT=2n"))
        self.assertEqual(status,422,body)
        self.assertIn(b"Only literal IS and N",body)
        self.assertNotIn(b"c_source",body)
        status,body=self.upload((ROOT/"examples/diode_clipper.cir").read_bytes())
        self.assertEqual(status,200,body)
        self.assertIn("netlist",json.loads(body))
        self.assertNotIn("c_source",json.loads(body))
