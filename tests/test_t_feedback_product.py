"""Gate 5 product boundary checks for an explicitly loaded resistor T."""
from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from app import ConverterHandler
from circuit2dsp.converter import analyze_netlist

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures/owned-opamp/t-feedback"
POSITIVE = (FIXTURE / "positive.cir").read_bytes()
NEGATIVE = tuple((FIXTURE / file).read_bytes() for file in
                 ("missing-shunt.cir", "unsupported-model.cir", "wrong-polarity.cir"))


class TFeedbackProductTests(unittest.TestCase):
    def test_exact_roles_allow_rename_reversed_resistor_ends_and_card_order(self):
        first = analyze_netlist(POSITIVE)
        aliased = POSITIVE.replace(b"minus", b"nfb").replace(b"tee", b"middle")
        rows = aliased.splitlines()
        variant = b"\n".join([rows[0], *reversed(rows[1:-1]), rows[-1]])
        variant = variant.replace(b"Rfa out middle", b"Rfa middle out")
        second = analyze_netlist(variant)
        self.assertEqual(first["kind"], "feedback_network")
        self.assertEqual(second["kind"], first["kind"])
        self.assertEqual(len(first["graph"]["components"]), 6)

    def test_wrong_roles_and_extras_cannot_use_alternative_guard(self):
        more = (
            POSITIVE.replace(b"Rsh tee 0 10k", b"Rsh tee out 10k"),  # duplicate arm
            POSITIVE.replace(b"Rload out 0 68k", b"Rload tee 0 68k"),  # no output load
            POSITIVE.replace(b"Rsh tee 0 10k", b"Csh tee 0 10n"),    # reactive shunt
            POSITIVE.replace(b".end", b"Rextra in tee 100k\n.end"),  # extra path
            POSITIVE.replace(b".end", b"Dextra out 0 DSI\n.end"),   # extra diode
            POSITIVE.replace(b".end", b"O2 a a in\n.end"),         # second amplifier
            POSITIVE.replace(b"O1 out minus 0", b"O1 out minus in"),  # wrong reference
        )
        for design in (*NEGATIVE, *more):
            with self.subTest(design=design), self.assertRaises(ValueError):
                analyze_netlist(design)

    def test_both_mounts_export_ideal_text_without_false_ready_negatives(self):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for mount in ("", "/circuit2vult"):
                for index, design in enumerate((POSITIVE, *NEGATIVE)):
                    with self.subTest(mount=mount, case=index):
                        client = HTTPConnection(*server.server_address, timeout=5)
                        try:
                            client.request("POST", mount + "/convert", design, {"Content-Type": "text/plain"})
                            response = client.getresponse()
                            body = response.read()
                            self.assertEqual(response.status, 422 if index else 200, body)
                            if index:
                                self.assertIsNone(response.getheader("Content-Disposition"))
                            else:
                                self.assertIn("feedback_network.vult", response.getheader("Content-Disposition"))
                        finally:
                            client.close()
                        client = HTTPConnection(*server.server_address, timeout=5)
                        try:
                            client.request("POST", mount + "/circuit-graph", design, {"Content-Type": "text/plain"})
                            response = client.getresponse()
                            body = response.read()
                            if index == 2:  # Unsupported primitive has no parseable graph.
                                self.assertEqual(response.status, 422, body)
                            else:
                                self.assertEqual(response.status, 200, body)
                                graph_response = json.loads(body)
                                self.assertIn("graph", graph_response)
                                if index:
                                    self.assertIn("The previous circuit remains active.", graph_response["message"])
                                else:
                                    self.assertIn("netlist", graph_response)
                                    self.assertNotIn("message", graph_response)
                        finally:
                            client.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    @unittest.skipUnless(shutil.which("node") and (ROOT / "node_modules/.bin/vultc").is_file(),
                         "requires the locked Vult compiler")
    def test_finite_cli_keeps_frozen_source_and_records_chosen_model(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            arguments = [sys.executable, "-m", "circuit2vult.circuit2vult"]
            for file in ("positive.cir", "missing-shunt.cir", "unsupported-model.cir", "wrong-polarity.cir"):
                out = root / file
                subprocess_result = subprocess.run([*arguments, str(FIXTURE / file), "--opamp", "80000",
                                                    "280000", "--out", out], cwd=ROOT,
                                                   capture_output=True, timeout=20)
                if file == "positive.cir":
                    self.assertEqual(subprocess_result.returncode, 0, subprocess_result.stdout)
                    report = json.loads((out / "report.json").read_text())
                    self.assertEqual(report["input_sha256"], sha256(POSITIVE).hexdigest())
                    self.assertEqual(report["measurement"]["opamp"],
                                     {"gain": 80000.0, "gbw_hz": 280000.0, "pole_hz": 3.5})
                    self.assertTrue((out / "Circuit.vult").is_file())
                else:
                    self.assertNotEqual(subprocess_result.returncode, 0)
                    self.assertFalse(out.exists())
