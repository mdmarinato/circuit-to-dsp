"""Exercise the default CLI from input bytes to measured export files."""

import json
import subprocess
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from circuit2dsp.converter import ROOT, analyze_netlist
from circuit2vult.automatic import convert

CLI = ROOT / "circuit2vult/circuit2vult.py"
EXAMPLES = ROOT / "examples"
KICAD = ROOT / "fixtures/kicad"


class AutomaticConversionTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        self.out = self.work / "measured filter"

    def invoke(self, path, *args, code=0):
        process = subprocess.run(
            [sys.executable, CLI, path, "--out", self.out, *args],
            cwd=self.work, text=True, capture_output=True, timeout=60,
        )
        self.assertEqual(process.returncode, code, process.stderr + process.stdout)
        return json.loads(process.stdout)

    def test_vector_to_measured_export_preserves_values_pins_and_exact_bytes(self):
        path = EXAMPLES / "vector_rc.pdf"
        self.assertEqual(self.invoke(path)["status"], "passed")
        report = json.loads((self.out / "report.json").read_text())
        self.assertEqual(report["input_sha256"], sha256(path.read_bytes()).hexdigest())
        self.assertEqual(report["hardware"], "not_run")
        self.assertEqual(len(report["measurement"]["points"]), 64)
        for name, key in (("circuit.cir", "netlist_sha256"), ("Circuit.vult", "source_sha256")):
            content = (self.out / name).read_bytes()
            self.assertEqual(sha256(content).hexdigest(), report["measurement"][key])
        parts = report["graph"]["components"]
        self.assertEqual([(p["id"], p["literal"], [pin["node"] for pin in p["pins"]]) for p in parts],
                         [("r1", "10k", ["in", "out"]), ("c1", "100n", ["out", "0"])])
        self.assertTrue(all("point" in pin for p in parts for pin in p["pins"]))
        self.assertIn("empty", self.invoke(path, code=1)["reason"])
        self.assertEqual(json.loads((self.out / "report.json").read_text()), report)

    def test_multi_page_and_nonlinear_exports(self):
        for name, analysis in (("loaded_rc_multipage.pdf", "ac"), ("diode_clipper.cir", "dc_tran")):
            with self.subTest(name=name):
                report = convert(EXAMPLES / name, self.work / name)
                self.assertEqual(report["status"], "passed")
                self.assertEqual(report["analysis"], analysis)
                if analysis == "ac":
                    self.assertEqual({p["origin"]["page"] for p in report["graph"]["components"]}, {1, 2})

    def test_ambiguous_inputs_and_controls_do_not_export(self):
        path = self.work / "directive.cir"
        path.write_text("R1 in out 10k\nC1 out 0 100n\n.tran 1u 10m\n")
        for source in (path, KICAD / "series_rlc_joined.pdf", KICAD / "sallen_key_swapped.pdf",
                       KICAD / "high_pass_open.pdf"):
            with self.subTest(source=source):
                self.assertEqual(self.invoke(source, code=1)["status"], "unverified")
                self.assertFalse(self.out.exists())

    def test_measured_mismatch_does_not_publish(self):
        wrong = analyze_netlist((EXAMPLES / "rc_high_pass.cir").read_bytes())
        with patch("circuit2vult.automatic.analyze_graph", return_value=wrong):
            report = convert(EXAMPLES / "vector_rc.pdf", self.out)
        self.assertEqual(report["status"], "failed")
        self.assertFalse(self.out.exists())
