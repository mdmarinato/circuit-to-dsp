"""Temporary inert parser fixtures for exact native multiport dispatch.

No operator data or physical measurements are used or persisted.
"""
from decimal import Decimal
import json
from unittest import TestCase
from unittest.mock import patch

import test_physical_capture_evidence
from test_scoped_capture_models import plan_doc
from test_scoped_capture_model_calibration import calibration_doc
from scripts.scoped_capture_models import ADDER, BUS_DRIVER, FILTER2_Q02, FILTER2_Q08
from scripts.scoped_capture_plan import load_plan
from scripts.scoped_capture_native import digest
from scripts.compare_scoped_physical_capture import compare


def zero_trace(lanes, frames=256):
    return ("time_s," + ",".join(k + "_v" for k in lanes) + "\n" +
            "".join(f"{Decimal(i)/48000}," + ",".join("0" for _ in lanes) + "\n"
                    for i in range(frames))).encode()


class ScopedCaptureModelDispatchTests(TestCase):
    def fixture(self, model):
        f = test_physical_capture_evidence.PhysicalReceiptTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        data = f.case
        doc = plan_doc(model)
        plan = load_plan(json.dumps(doc).encode(), model)
        cal = calibration_doc(model, plan)
        data["calibration"].update(instrument=cal["instrument"],
                                   performed_utc=cal["performed_utc"], uncertainty=cal["uncertainty"])
        data["predeclared_limits"]["criteria"] = doc["criteria"]
        data["predeclared_limits"]["frozen_utc"] = "2026-01-02T12:00:00Z"
        data["fit"][0]["captured_utc"] = "2026-01-02T00:00:00Z"
        pair = data["held_out"][0]
        pair["captured_utc"] = "2026-01-03T00:00:00Z"
        def put(record, content):
            (f.home / record["path"]).write_bytes(content)
            record["sha256"] = digest(content)
        put(data["model"], model.identity_bytes())
        put(data["predeclared_limits"]["record"], json.dumps(doc).encode())
        put(data["calibration"]["record"], json.dumps(cal).encode())
        put(pair["input"], zero_trace(model.input_channels, plan.frames))
        put(pair["output"], zero_trace(model.output_channels, plan.frames))
        f.write(data)
        return f, data, pair, put

    def test_actual_native_dispatch_for_both_exact_shapes(self):
        for model in (ADDER, BUS_DRIVER):
            f, data, pair, _ = self.fixture(model)
            with self.subTest(model=model.slug):
                r = compare(f.receipt, "held-out")
                self.assertEqual(r["model_schema"], model.schema)
                self.assertEqual(r["input_channels"], list(model.input_channels))
                self.assertEqual(r["output_channels"], list(model.output_channels))
                self.assertEqual(set(r["score"]["lanes"]), set(model.output_channels))
                self.assertTrue(all(v["voltage_verdict"] == "matched" for v in r["score"]["lanes"].values()))
                self.assertTrue(r["prediction_model_bound"])
                self.assertFalse(r["hardware_verified"])
                self.assertEqual(r["input_sha256"], pair["input"]["sha256"])
                self.assertEqual(r["output_sha256"], pair["output"]["sha256"])

    def test_filter2_full_settle_actual_dispatch_and_short_plan_refusal(self):
        for model in (FILTER2_Q02, FILTER2_Q08):
            f, data, pair, put = self.fixture(model)
            result = compare(f.receipt, "held-out")
            self.assertEqual(result["model_schema"], model.schema)
            self.assertEqual(result["score"]["score_start"], 48000)
            self.assertTrue(all(row["voltage_verdict"] == "matched" for row in result["score"]["lanes"].values()))
            self.assertFalse(result["hardware_verified"])
            d = plan_doc(model)
            d["window"]["start"] = 47999
            put(data["predeclared_limits"]["record"], json.dumps(d).encode())
            f.write(data)
            with patch("scripts.compare_scoped_physical_capture.predict") as runner:
                with self.assertRaisesRegex(ValueError, "settling"):
                    compare(f.receipt, "held-out")
                runner.assert_not_called()

    def test_swapped_header_and_cross_profile_only_refuse(self):
        for model, other in ((ADDER, BUS_DRIVER), (BUS_DRIVER, ADDER)):
            f, data, pair, put = self.fixture(model)
            put(pair["output"], zero_trace(model.output_channels[::-1]))
            f.write(data)
            with patch("scripts.compare_scoped_physical_capture.predict") as runner:
                with self.assertRaisesRegex(ValueError, "header required"):
                    compare(f.receipt, "held-out")
                put(pair["output"], zero_trace(model.output_channels))
                put(data["model"], other.identity_bytes())
                f.write(data)
                with self.assertRaises(ValueError):
                    compare(f.receipt, "held-out")
                runner.assert_not_called()
