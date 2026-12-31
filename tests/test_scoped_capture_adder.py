"""Actual trusted six-lane Adder runner, synthetic inputs only."""
from decimal import Decimal
import json
from unittest import TestCase
from unittest.mock import patch

from scripts.scoped_capture_adder import identity_bytes, predict, INPUT_HEADER, OUTPUT_HEADER
from scripts.scoped_capture_trace import parse_trace
from scripts.scoped_capture_score import parse_prediction
from scripts.scoped_capture_native import digest


def trace(frames, driver):
    return ("time_s," + ",".join(k + "_v" for k in INPUT_HEADER) + "\n" +
            "".join(f"{Decimal(i)/48000}," + ",".join("0.01" if k == driver else "0"
                    for k in range(6)) + "\n" for i in range(frames))).encode()


class ScopedCaptureAdderTests(TestCase):
    def test_actual_six_lanes_distinct_output_buses(self):
        model = identity_bytes()
        for driver, active in ((0, 0), (5, 1)):
            a = parse_trace(trace(512, driver), INPUT_HEADER, input_trace=True)
            raw, bound = predict(a, model)
            rows = parse_prediction(raw, OUTPUT_HEADER, 512)
            self.assertGreater(max(abs(row[active]) for row in rows), 0)
            self.assertTrue(all(row[1-active] == 0 for row in rows))
            self.assertEqual(bound["timestamped_input_sha256"], a.sha256)
            self.assertEqual(bound["runner_input_sha256"], digest(a.runner_csv()))
            self.assertEqual(bound["prediction_sha256"], digest(raw))
            self.assertTrue(bound["prediction_model_bound"])
            self.assertFalse(bound["hardware_verified"])

    def test_changed_boundary_and_wrong_lanes_refused_before_execution(self):
        a = parse_trace(trace(32, 0), INPUT_HEADER, input_trace=True)
        wrong = json.loads(identity_bytes())
        wrong["source_load_ohm"] = [4700, 220000, 82000]
        with patch("scripts.scoped_capture_adder.run") as runner:
            with self.assertRaisesRegex(ValueError, "descriptor differs"):
                predict(a, json.dumps(wrong).encode())
            two = parse_trace(b"time_s,in1_v,in2_v\n0,0,0\n.00002083333333333333,0,0\n",
                              ("in1", "in2"), input_trace=True)
            with self.assertRaisesRegex(ValueError, "input lanes"):
                predict(two, identity_bytes())
            runner.assert_not_called()
