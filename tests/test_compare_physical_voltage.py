"""Synthetic parser/comparison controls; no physical measurements."""
import hashlib
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from scripts import compare_physical_voltage as tool
import test_physical_capture_evidence


class VoltageComparisonTests(unittest.TestCase):
    def setUp(self):
        fixture = test_physical_capture_evidence.PhysicalReceiptTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture
        self.receipt = fixture.receipt
        self.data = fixture.case
        self.pred = fixture.home / "prediction.csv"
        self.pair = self.data["held_out"][0]
        self.pair["sample_rate_hz"] = 1000
        self.data["predeclared_limits"]["criteria"] = {
            "time_grid_error_s": {"unit": "s", "operator": "<=", "value": 1e-7},
            "max_abs_voltage_error": {"unit": "V", "operator": "<=", "value": .05},
        }
        self.data["calibration"]["uncertainty"] = {
            "time_grid_error_s": {"unit": "s", "value": 1e-9},
            "max_abs_voltage_error": {"unit": "V", "value": .01},
        }
        self.trace("input", "time_s,vin_v\n0,0\n.001,1\n.002,2\n")
        self.trace("output", "time_s,vout_v\n0,0\n.001,.5\n.002,.6\n")

    def trace(self, key, value):
        p = self.fixture.home / self.pair[key]["path"]
        p.write_bytes(value.encode())
        self.pair[key]["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
        self.fixture.write(self.data)

    def result(self, last="0.6"):
        self.pred.write_text("time_s,vout_pred_v\n0,0\n.001,.5\n.002," + last + "\n")
        return tool.compare(self.receipt, "HELD-OUT", self.pred)

    def test_voltage_band(self):
        for value, status in ((".63", "matched"), (".65", "indeterminate"), (".67", "outside")):
            result = self.result(value)
            self.assertEqual(status, result["voltage_verdict"])
            self.assertEqual(3, result["rows"])
            for gate in ("hardware_verified", "fit_verified", "independence_verified"):
                self.assertFalse(result[gate])

    def test_mismatched_and_invalid_timestamps(self):
        self.trace("output", "time_s,vout_v\n0,0\n.00101,.5\n.002,.6\n")
        with self.assertRaisesRegex(ValueError, "grids differ"):
            self.result()
        self.trace("output", "time_s,vout_v\n0,0\n.001,.5\n.001,.6\n")
        with self.assertRaisesRegex(ValueError, "ascending"):
            self.result()
        self.trace("input", "time_s,vin_v\n0,0\n.001,1\n.003,2\n")
        self.trace("output", "time_s,vout_v\n0,0\n.001,.5\n.003,.6\n")
        self.pred.write_text("time_s,vout_pred_v\n0,0\n.001,.5\n.003,.6\n")
        with self.assertRaisesRegex(ValueError, "frozen tolerance"):
            tool.compare(self.receipt, "held-out", self.pred)

    def test_bad_prediction_and_no_fit_pair(self):
        with self.assertRaisesRegex(ValueError, "numeric SI"):
            self.result("nan")
        with self.assertRaisesRegex(ValueError, "explicitly held-out"):
            tool.compare(self.receipt, "fit", self.pred)

    def test_recheck_bytes_after_receipt_validation(self):
        for path, pattern in ((self.receipt, "Receipt changed"),
                              (self.fixture.home / self.pair["input"]["path"], "Capture changed")):
            original = path.read_bytes()
            def changed(receipt):
                validated = real_checker(receipt)
                path.write_bytes(original + b"\n")
                return validated
            real_checker = tool.check_receipt
            with patch.object(tool, "check_receipt", side_effect=changed):
                with self.assertRaisesRegex(ValueError, pattern):
                    self.result()
            path.write_bytes(original)


    def test_absolute_clock_does_not_alias_distinct_decimal_grid(self):
        self.pair["sample_rate_hz"] = 1024
        self.data["predeclared_limits"]["criteria"]["time_grid_error_s"]["value"] = 5e-10
        self.data["calibration"]["uncertainty"]["time_grid_error_s"]["value"] = 0
        self.trace("input", "time_s,vin_v\n100000000,1\n100000000.0009765625,2\n100000000.001953125,3\n")
        self.trace("output", "time_s,vout_v\n100000000.0,1\n100000000.00097656250,2\n100000000.001953125,3\n")
        self.pred.write_text("time_s,vout_pred_v\n1e8,1\n100000000.0009765625,2\n100000000.001953125,3\n")
        self.assertEqual("matched", tool.compare(self.receipt, "held-out", self.pred)["voltage_verdict"])
        self.pred.write_text("time_s,vout_pred_v\n100000000.000000001,1\n100000000.0009765635,2\n100000000.001953126,3\n")
        with self.assertRaisesRegex(ValueError, "grids differ"):
            tool.compare(self.receipt, "held-out", self.pred)

    def test_acceptance_boundary_and_bounded_decimal(self):
        self.assertEqual("matched", self.result(".64")["voltage_verdict"])
        self.assertEqual("indeterminate", self.result(".66")["voltage_verdict"])
        self.assertEqual("outside", self.result(".66000000000000000000001")["voltage_verdict"])
        with self.assertRaisesRegex(ValueError, "precision or exponent"):
            self.result("1e-100000")

    def test_peer_strict_outside_boundary(self):
        self.data["predeclared_limits"]["criteria"]["max_abs_voltage_error"]["value"] = .02
        self.fixture.write(self.data)
        self.assertEqual("indeterminate", self.result(".63")["voltage_verdict"])


    def test_cli_synthetic_handoff(self):
        for voltage, expected in ((".63", "matched"),
                                  (".65", "indeterminate"),
                                  (".67", "outside")):
            self.pred.write_text("time_s,vout_pred_v\n0,0\n.001,.5\n.002," + voltage + "\n")
            out = subprocess.check_output(
                [sys.executable, "scripts/compare_physical_voltage.py",
                 str(self.receipt), "HELD-OUT", str(self.pred)],
                cwd=test_physical_capture_evidence.ROOT,
            )
            report = json.loads(out)
            self.assertEqual(report["voltage_verdict"], expected)
            self.assertFalse(report["hardware_verified"])
