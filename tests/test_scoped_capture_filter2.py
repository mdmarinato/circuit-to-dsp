"""Actual fixed LP native prediction; synthetic input samples only."""
from decimal import Decimal
import json
from unittest import TestCase
from unittest.mock import patch

from scripts.scoped_capture_filter2 import identity_bytes, predict, INPUT_HEADER, OUTPUT_HEADER
from scripts.scoped_capture_trace import parse_trace
from scripts.scoped_capture_score import parse_prediction
from scripts.scoped_capture_native import digest


class ScopedCaptureFilter2Tests(TestCase):
    def test_actual_both_q_identities_and_unqualified_boundaries(self):
        raw = ("time_s,in1_v,in2_v\n" + "".join(
            f"{Decimal(i)/48000},{.01 if i==0 else 0},0\n" for i in range(512))).encode()
        a = parse_trace(raw, INPUT_HEADER, input_trace=True)
        outputs = []
        for q in (.2, .8):
            model = identity_bytes(q)
            descriptor = json.loads(model)
            self.assertEqual(descriptor["minimum_scoring_start_samples"], 48000)
            self.assertEqual(descriptor["mode"], "lp")
            for flag in ("short_settle_qualified", "transient_qualified", "DC_offset_qualified",
                         "whole_circuit_DSP_qualified", "actual_vendor_model_qualified"):
                self.assertFalse(descriptor[flag])
            prediction, report = predict(a, model, q)
            rows = parse_prediction(prediction, OUTPUT_HEADER, 512)
            self.assertTrue(any(row[0] for row in rows))
            self.assertTrue(all(row[1] == 0 for row in rows))
            self.assertEqual(report["runner_input_sha256"], digest(a.runner_csv()))
            self.assertTrue(report["prediction_model_bound"])
            self.assertFalse(report["hardware_verified"])
            outputs.append(prediction)
        self.assertNotEqual(*outputs)

    def test_q_cross_identity_refuses_before_actual_run(self):
        a = parse_trace(b"time_s,in1_v,in2_v\n0,0,0\n.00002083333333333333,0,0\n",
                        INPUT_HEADER, input_trace=True)
        with patch("scripts.scoped_capture_filter2.run") as runner:
            with self.assertRaisesRegex(ValueError, "descriptor differs"):
                predict(a, identity_bytes(.2), .8)
            with self.assertRaises(ValueError):
                predict(a, identity_bytes(.2), .5)
            runner.assert_not_called()
