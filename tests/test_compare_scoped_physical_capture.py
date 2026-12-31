"""Inert local test data only; no physical receipt is created or certified.

The operator-declared schema is exercised in temporary parser fixtures only,
as in existing v1 receipt tests; all voltage samples here are synthetic zeros.
"""
from copy import deepcopy
from decimal import Decimal
import json
import subprocess
import sys
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import test_physical_capture_evidence
import test_scoped_capture_calibration
from scripts.scoped_capture_attenuverter import identity_bytes, digest
from scripts.scoped_capture_plan import VOLTAGE
from scripts.compare_scoped_physical_capture import compare


class CompareScopedPhysicalCaptureTests(TestCase):
    def setUp(self):
        fixture = test_physical_capture_evidence.PhysicalReceiptTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture
        self.receipt = fixture.receipt
        self.data = fixture.case
        self.pair = self.data["held_out"][0]
        schema = test_scoped_capture_calibration.ScopedCaptureCalibrationTests()
        schema.setUp()
        self.plan_fixture = test_scoped_capture_calibration.test_scoped_capture_plan.ScopedCapturePlanTests()
        self.plan_fixture.setUp()
        plan = deepcopy(self.plan_fixture.doc)
        plan["frames"] = 256
        plan["window"]["start"] = 64
        plan["window"]["count"] = 64
        self.plan_doc = plan
        self.data["predeclared_limits"]["criteria"] = plan["criteria"]
        self.data["calibration"].update(instrument=schema.doc["instrument"],
                                        performed_utc=schema.doc["performed_utc"],
                                        uncertainty=schema.doc["uncertainty"])
        self.pair["captured_utc"] = "2026-01-03T00:00:00Z"
        self.data["fit"][0]["captured_utc"] = "2026-01-02T00:00:00Z"
        self.data["predeclared_limits"]["frozen_utc"] = "2026-01-02T12:00:00Z"
        self.put(self.data["model"], identity_bytes())
        self.put(self.data["predeclared_limits"]["record"], json.dumps(plan).encode())
        self.put(self.data["calibration"]["record"], json.dumps(schema.doc).encode())
        for key, prefix in (("input", "in"), ("output", "out")):
            raw = (f"time_s,{prefix}1_v,{prefix}2_v\n" + "".join(
                f"{Decimal(i)/48000},0,0\n" for i in range(256))).encode()
            self.put(self.pair[key], raw)
        self.fixture.write(self.data)

    def put(self, record, content):
        (self.fixture.home / record["path"]).write_bytes(content)
        record["sha256"] = digest(content)

    def test_cli_actual_runner_and_refusals(self):
        root = Path(__file__).resolve().parents[1]
        command = [sys.executable, str(root / "scripts/compare_scoped_physical_capture.py"),
                   str(self.receipt)]
        good = subprocess.run(command + ["HELD-OUT"], cwd=root, capture_output=True, timeout=60)
        self.assertEqual(good.returncode, 0, good.stderr)
        result = json.loads(good.stdout)
        self.assertTrue(result["prediction_model_bound"])
        self.assertFalse(result["hardware_verified"])
        self.assertEqual(result["input_sha256"], self.pair["input"]["sha256"])
        self.assertEqual(result["output_sha256"], self.pair["output"]["sha256"])
        self.assertEqual(result["model_sha256"], self.data["model"]["sha256"])
        self.assertEqual(result["limits_sha256"], self.data["predeclared_limits"]["record"]["sha256"])
        bad = subprocess.run(command + ["fit"], cwd=root, capture_output=True, timeout=60)
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(bad.stdout, b"")
        self.assertIn(b"explicitly held-out", bad.stderr)
        extra = subprocess.run(command + ["held-out", "arbitrary.csv"], cwd=root,
                               capture_output=True, timeout=60)
        self.assertEqual(extra.returncode, 2)
        self.assertEqual(extra.stdout, b"")
        self.assertIn(b"unrecognized arguments", extra.stderr)

    def test_actual_native_zero_fixture_and_no_physical_verification(self):
        r = compare(self.receipt, "held-out")
        self.assertTrue(r["prediction_model_bound"])
        self.assertEqual(r["physical_fidelity"], "not_verified")
        self.assertEqual(["matched", "matched"], [x["voltage_verdict"] for x in r["score"]["lanes"].values()])
        for k in ("hardware_verified", "independence_verified", "fit_verified",
                  "calibration_verified", "whole_circuit_DSP_qualified"):
            self.assertFalse(r[k])

    def test_changed_artifact_after_native_run_refused(self):
        from scripts.scoped_capture_attenuverter import predict
        def mutate(*args):
            result = predict(*args)
            target = self.fixture.home / self.pair["output"]["path"]
            target.write_bytes(target.read_bytes() + b"\n")
            return result
        with patch("scripts.compare_scoped_physical_capture.predict", side_effect=mutate):
            with self.assertRaisesRegex(ValueError, "SHA-256 differs"):
                compare(self.receipt, "held-out")

    def test_wrong_plan_receipt_criteria_or_synthetic_provenance_rejected_before_run(self):
        with patch("scripts.compare_scoped_physical_capture.predict") as runner:
            with self.assertRaisesRegex(ValueError, "held-out"):
                compare(self.receipt, "fit")
            self.data["predeclared_limits"]["criteria"][VOLTAGE[0]]["value"] = .002
            self.fixture.write(self.data)
            with self.assertRaisesRegex(ValueError, "criteria differ"):
                compare(self.receipt, "held-out")
            self.data["provenance"] = "synthetic"
            self.fixture.write(self.data)
            with self.assertRaisesRegex(ValueError, "not synthetic"):
                compare(self.receipt, "held-out")
            runner.assert_not_called()
