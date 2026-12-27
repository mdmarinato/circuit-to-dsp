"""Check the compressor's paired preview and generated source through localhost."""

import base64
import hashlib
from http.client import HTTPConnection
from http.server import HTTPServer
from io import BytesIO
import json
import shutil
from tempfile import TemporaryDirectory
from pathlib import Path
from threading import Thread
import unittest
from unittest.mock import patch
import wave

import numpy as np

from app import ConverterHandler
from circuit2vult.compressor_upload import compressor_artifacts, demo_input
from scripts.check_factory_compressor import SOURCE, native_backend, render


def pcm(encoded):
    with wave.open(BytesIO(base64.b64decode(encoded)), "rb") as w:
        assert (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes()) == (1,2,48000,96000)
        return np.frombuffer(w.readframes(w.getnframes()),dtype="<i2")


class CompressorUpload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = HTTPServer(("127.0.0.1",0),ConverterHandler)
        cls.addClassCleanup(server.server_close)
        cls.address = server.server_address
        worker = Thread(target=server.serve_forever,daemon=True)
        worker.start()
        cls.addClassCleanup(worker.join)
        cls.addClassCleanup(server.shutdown)

    def post(self,data):
        conn = HTTPConnection(*self.address,timeout=10)
        try:
            conn.request("POST","/circuit2vult/circuit-graph",data,{"Content-Type":"text/plain"})
            response=conn.getresponse()
            body=response.read()
            self.assertEqual(response.getheader("Cache-Control"),"no-store")
            return response.status,body
        finally:
            conn.close()

    def test_preview_hashes_and_parameters_bind_to_the_source(self):
        for data,release in ((SOURCE,80),(SOURCE.replace(b"/80000",b"/160000"),160)):
            with patch("app.subprocess.run",side_effect=AssertionError("No uploaded deck execution")):
                status,data_json=self.post(data)
            self.assertEqual(status,200,data_json)
            model=json.loads(data_json)
            self.assertEqual(model["kind"],"generated_compressor")
            self.assertEqual(model["source_sha256"],hashlib.sha256(data).hexdigest())
            self.assertAlmostEqual(model["release_ms"],release)
            self.assertEqual(model["ratio"],4)
            for hash_key,payload in (
                ("c_sha256",model["c_source"].encode()),("wav_sha256",base64.b64decode(model["wav"])),
                ("dry_wav_sha256",base64.b64decode(model["dry_wav"])),
            ):
                self.assertEqual(model[hash_key],hashlib.sha256(payload).hexdigest())
            dry,wet=pcm(model["dry_wav"]),pcm(model["wav"])
            self.assertTrue(np.all(np.abs(wet.astype(float)) <= np.abs(dry.astype(float))+1))
            self.assertLess(np.linalg.norm(wet),.6*np.linalg.norm(dry))

    def test_unsupported_topology_does_not_create_artifacts(self):
        for broken in (SOURCE.replace(b"Bcharge 0 env",b"Bcharge env 0"),
                       SOURCE.replace(b"Cdet env 0",b"Cdet gain 0"),
                       SOURCE.replace(b".end",b".include anything.lib\n.end")):
            with patch("app.subprocess.run",side_effect=AssertionError("No uploaded deck execution")):
                status,body=self.post(broken)
            self.assertEqual(status,422)
            expected = (b"SPICE model file directive" if b".include " in broken
                        else b"Unsupported compressor")
            self.assertIn(expected, body)
            self.assertNotIn(b"c_source",body)

    @unittest.skipUnless(shutil.which("cc"),"C compiler required")
    def test_native_export_reproduces_the_preview(self):
        model=compressor_artifacts(SOURCE)
        with TemporaryDirectory() as tmp:
            native=native_backend(SOURCE,Path(tmp),"local-compressor")
            _,wet=render(native,48000,demo_input(),64)
        expected=np.rint(wet*32767).astype(int)
        self.assertLessEqual(int(np.max(np.abs(expected-pcm(model["wav"]).astype(int)))),1)
