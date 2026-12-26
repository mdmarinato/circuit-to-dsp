"""Verify dependency diagnostics and typed routing without any media."""

import hashlib
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from pathlib import Path
from threading import Thread
import unittest
from unittest.mock import patch

from app import ConverterHandler, drive_artifacts
from circuit2vult.drive_factory import compile_drive

DRIVE = (Path(__file__).resolve().parents[1] / "fixtures/factory/antiparallel-drive.cir").read_bytes()


class DependencyDispatchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        cls.addClassCleanup(server.server_close)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        cls.addClassCleanup(worker.join)
        cls.addClassCleanup(server.shutdown)
        cls.address = server.server_address

    def post(self, path, raw):
        conn = HTTPConnection(*self.address, timeout=5)
        try:
            conn.request("POST", path, raw, {"Content-Type": "text/plain"})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def test_active_dependencies_report_original_line_before_typed_profile(self):
        # This would previously enter the drive path and report its four-part
        # topology instead of the exact unfulfilled dependency.
        for spelling in (b".include", b".InC", b".LIB"):
            for prefix in (b"", b"\xef\xbb\xbf"):
                data = prefix + b"* authored test\r\n\r\n \t" + spelling + b" model-hidden.lib\r\n" + DRIVE
                for mount in ("", "/circuit2vult"):
                    with self.subTest(spelling=spelling, prefix=prefix, mount=mount), patch(
                        "circuit2vult.drive_upload.demo_input", side_effect=AssertionError("Unexpected media.")
                    ), patch("app.drive_artifacts", wraps=drive_artifacts) as typed:
                        status, payload = self.post(mount + "/circuit-graph", data)
                        self.assertEqual(status, 422, payload)
                        self.assertIn(b"SPICE model file directive (" + spelling.lower() + b") on line 3", payload)
                        self.assertNotIn(b"model-hidden.lib", payload)
                        typed.assert_not_called()

    def test_conductance_option_refusal_and_clean_retry_on_both_mounts(self):
        baseline = b"R1 in out 10k\nD1 out 0 DSI"
        with patch("wave.open", side_effect=AssertionError("Unexpected media")):
            for mount in ("", "/circuit2vult"):
                for path in ("/circuit-graph", "/convert", "/analyze", "/netlist", "/wdf"):
                    for name in (b"gmin", b"rshunt"):
                        with self.subTest(mount=mount, path=path, name=name):
                            deck = baseline + b"\n.opt reltol=1e-8\n+ " + name + b"=1m"
                            status, body = self.post(mount + path, deck)
                            self.assertEqual(status, 422, body)
                            self.assertIn(b"conductance option (" + name + b") on line 4", body)
                for path in ("/circuit-graph", "/netlist"):
                    self.assertEqual(self.post(mount + path, baseline)[0], 200)

    def test_commented_dependency_keeps_numeric_typed_route_and_exact_bytes(self):
        data = DRIVE.replace(b".end", b"* .include is a comment\n.end")
        self.assertEqual(compile_drive(data), compile_drive(DRIVE))
        for mount in ("", "/circuit2vult"):
            with self.subTest(mount=mount), patch(
                "app.drive_artifacts", side_effect=lambda raw: {
                    "ohms": compile_drive(raw).ohms, "sha256": hashlib.sha256(raw).hexdigest()
                }
            ) as typed:
                status, payload = self.post(mount + "/circuit-graph", data)
                self.assertEqual(status, 200, payload)
                self.assertEqual(json.loads(payload),
                                 {"ohms": 4700.0, "sha256": hashlib.sha256(data).hexdigest()})
                typed.assert_called_once_with(data)
