"""Regression checks for the experimental validator's evidence requirements."""

import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from circuit2vult.validate import parse_spice_raw_binary, VultValidator

ROOT = Path(__file__).resolve().parents[1]


class PipelineValidationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.blocks = self.directory / "blocks.json"

    def run_validation(self, blocks):
        self.blocks.write_text(json.dumps({"blocos": blocks}))
        process = subprocess.run(
            [sys.executable, ROOT / "circuit2vult/validate.py", self.blocks,
             self.directory, "--spice-dir", self.directory],
            capture_output=True, text=True,
        )
        self.assertEqual(process.returncode, 1, process.stderr)
        report = json.loads((self.directory / "validation_report.json").read_text())
        self.assertEqual(report["status"], "unverified")
        self.assertEqual(report["resultados"], [])
        self.assertEqual(report["resumo"]["passaram"], 0)
        return report

    def test_spice_only_cannot_pass_even_with_cached_dc(self):
        raw = self.directory / "filter.raw"
        raw.write_bytes(b"Flags: real\nNo. Variables: 1\nNo. Points: 1\n"
                        b"Variables:\n0\tv(out)\tvoltage\nBinary:\n" + struct.pack("d", 2.5))
        self.assertEqual(parse_spice_raw_binary(raw)["dc"], {"v(out)": 2.5})
        (self.directory / "filter.vult").touch()
        (self.directory / "filter.cir").touch()
        report = self.run_validation([{"nome": "filter", "tipo": "VCF"}])
        self.assertIn("Vult response", report["unverified"][0]["reason"])

    def test_empty_or_missing_inputs_cannot_pass(self):
        self.run_validation([])
        report = self.run_validation([{"nome": "VCF", "tipo": "VCF"}])
        self.assertIn("Missing", report["unverified"][0]["reason"])

    def test_ac_uses_measured_complex_samples_and_rejects_truncation(self):
        raw = self.directory / "filter.raw"
        raw.write_bytes(b"Flags: complex\nNo. Variables: 2\nNo. Points: 2\nVariables:\n"
                        b"0 frequency frequency\n1 v(out) voltage\nBinary:\n"
                        + struct.pack("8d", 10, 0, 1, -0.5, 100, 0, 0.2, -0.1))
        self.assertEqual(parse_spice_raw_binary(raw)["ac"], [(10, 1-0.5j), (100, 0.2-0.1j)])
        raw.write_bytes(raw.read_bytes()[:-1])
        self.assertEqual(parse_spice_raw_binary(raw)["ac"], [])

    def test_missing_dc_nodes_cannot_count_as_zero_volts(self):
        validator = VultValidator(self.directory, self.directory)
        with self.assertRaises(ValueError):
            validator.compare_dc({"out": 0}, {})
        self.assertTrue(validator.compare_dc({"out": 1}, {"out": 1}).passou)
        self.assertFalse(validator.compare_dc({"out": 1}, {"out": 0}).passou)

    def test_skip_failed_still_signals_missing_validation_inputs(self):
        process = subprocess.run(
            [sys.executable, ROOT / "circuit2vult/circuit2vult.py",
             ROOT / "examples/vector_rc.pdf", "--out", self.directory,
             "--start", "validate", "--skip-failed"],
            capture_output=True, text=True,
        )
        self.assertEqual(process.returncode, 1, process.stderr)
        self.assertIn("Skipping validate", process.stdout)

    def test_explicit_simulation_failure_is_not_success(self):
        self.blocks.write_text("{}")
        result = subprocess.run(
            [sys.executable, ROOT / "circuit2vult/spice.py", self.blocks, self.blocks,
             self.directory / "empty.cir", "--sim"],
            env={"PATH": str(self.directory)}, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("Simulation failed", result.stderr)
