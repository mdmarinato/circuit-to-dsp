"""Actual hosted route tests: one native report; no conversion or execution."""

import hashlib
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from threading import Thread
import unittest
from unittest.mock import patch

from app import ConverterHandler

# Authored separately; the upstream Dune bytes are not distributed here.
SOURCE = b"""Test oscillator using explicit native SPICE
VMAIN rail 0 8.7
RMAIN rail clock 22k
CT clock 0 53n IC=0.4
SClock clock 0 clock 0 Timing
.model Timing sw (vt=3.5 vh=1.3 ron=270 roff=3meg)
.tran 10u 25m UIC
.end"""


class NativeSelfSensingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        cls.address = server.server_address
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(server.shutdown)

    def post(self, path, raw):
        c = HTTPConnection(*self.address, timeout=5)
        try:
            c.request("POST", path, raw, {"Content-Type": "text/plain"})
            response = c.getresponse()
            return response.status, response.read()
        finally:
            c.close()

    def test_hash_terminals_startup_and_no_execution_or_export(self):
        with patch("app.subprocess.run", side_effect=AssertionError("upload must not run a simulator")):
            for mount in ("", "/circuit2vult"):
                with self.subTest(mount=mount):
                    status, body = self.post(mount + "/circuit-graph", SOURCE)
                    self.assertEqual(status, 200, body)
                    payload = json.loads(body)
                    self.assertEqual(set(payload), {"kind", "native_switch_inspection", "message"})
                    self.assertEqual(payload["kind"], "native_self_sensing_switch_inspection")
                    self.assertIn("previous circuit remains active", payload["message"])
                    report = payload["native_switch_inspection"]
                    self.assertEqual(report["source_sha256"], hashlib.sha256(SOURCE).hexdigest())
                    self.assertEqual(report["nodes"], {"supply": "rail", "observed": "clock", "return": "0"})
                    self.assertEqual(report["components"]["s"]["contacts"], {
                        "positive": "clock", "negative": "0", "control_positive": "clock", "control_negative": "0"})
                    self.assertEqual(report["components"]["c"]["literal"], "CT clock 0 53n IC=0.4")
                    self.assertEqual(report["model"]["roff_ohms"], 3e6)
                    self.assertEqual(report["startup"], {"ic_v": .4, "state_hint": None, "effective_state": "off",
                                                        "uic": True, "reason": "ic_below_lower_threshold"})
                    self.assertIs(report["transient"]["executed"], False)
                    self.assertAlmostEqual(report["transient"]["step_s"], 1e-5)
                    for endpoint in ("/convert", "/netlist", "/analyze"):
                        status, body = self.post(mount + endpoint, SOURCE)
                        self.assertEqual(status, 422, body)
                        self.assertIn(b"inspection-only", body)

    def test_refuses_branch_directives_and_ambiguous_startup(self):
        negatives = {
            "wrong branch": SOURCE.replace(b"clock 0 clock 0 Timing", b"clock 0 rail 0 Timing"),
            "load": SOURCE.replace(b".end", b"Rload clock 0 8800\n.end"),
            "forbidden include": SOURCE.replace(b".end", b'.include "other.cir"\n.end'),
            "directive as title": SOURCE.replace(b"Test oscillator using explicit native SPICE", b".include local"),
            "ambiguous default state": SOURCE.replace(b"IC=0.4", b"IC=3.5"),
            "missing IC": SOURCE.replace(b" IC=0.4", b""),
            "missing UIC": SOURCE.replace(b" UIC", b""),
            "explicit incompatible ON": SOURCE.replace(b"0 Timing", b"0 Timing ON"),
            "cannot oscillate": SOURCE.replace(b"roff=3meg", b"roff=1200"),
            "duplicate parameters": SOURCE.replace(b"vt=3.5", b"vt=3.5 vt=2.8"),
            "bare CR": SOURCE.replace(b"\n", b"\r"),
        }
        for mount in ("", "/circuit2vult"):
            for name, raw in negatives.items():
                with self.subTest(mount=mount, case=name):
                    for route in ("/circuit-graph", "/convert"):
                        status, body = self.post(mount + route, raw)
                        self.assertEqual(status, 422, body)
                        self.assertNotIn(b"native_switch_inspection", body)

    def test_explicit_off_in_hysteresis_band(self):
        raw = SOURCE.replace(b"IC=0.4", b"IC=3.5").replace(b"0 Timing", b"0 Timing OFF")
        status, body = self.post("/circuit-graph", raw)
        self.assertEqual(status, 200, body)
        startup = json.loads(body)["native_switch_inspection"]["startup"]
        self.assertEqual((startup["state_hint"], startup["effective_state"]), ("off", "off"))
        self.assertEqual(startup["reason"], "explicit_off")
