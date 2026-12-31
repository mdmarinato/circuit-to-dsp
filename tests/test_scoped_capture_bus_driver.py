"""Actual trusted six-observation native adapter on synthetic AC inputs."""
from decimal import Decimal
import json
from unittest import TestCase
from unittest.mock import patch

from scripts.scoped_capture_bus_driver import identity_bytes, predict, INPUT_HEADER, OUTPUT_HEADER
from scripts.scoped_capture_trace import parse_trace
from scripts.scoped_capture_score import parse_prediction
from scripts.scoped_capture_native import digest


def trace(frames, driver):
    return ("time_s,in1_v,in2_v\n" +
            "".join(f"{Decimal(i)/48000}," + ("0.01,0" if driver == 0 else "0,0.01") + "\n"
                    for i in range(frames))).encode()


class ScopedCaptureBusDriverTests(TestCase):
    def test_actual_six_observations_and_closed_terminal_alias(self):
        model = identity_bytes()
        descriptor = json.loads(model)
        for key in ("gate_threshold_qualified", "whole_circuit_DSP_qualified",
                    "actual_power_qualified", "bus_interaction_qualified"):
            self.assertFalse(descriptor[key])
        for driver, active in ((0, (0, 1, 4)), (1, (2, 3, 5))):
            inputs = parse_trace(trace(512, driver), INPUT_HEADER, input_trace=True)
            data, bound = predict(inputs, model)
            rows = parse_prediction(data, OUTPUT_HEADER, 512)
            for j in active:
                self.assertGreater(max(abs(row[j]) for row in rows), 0)
            for j in set(range(6)) - set(active):
                self.assertTrue(all(row[j] == 0 for row in rows))
            self.assertTrue(all(row[1] == row[4] and row[3] == row[5] for row in rows))
            self.assertEqual(bound["runner_input_sha256"], digest(inputs.runner_csv()))
            self.assertEqual(bound["prediction_sha256"], digest(data))
            self.assertTrue(bound["prediction_model_bound"])
            self.assertFalse(bound["hardware_verified"])

    def test_switch_change_and_output_order_change_refuse_before_runner(self):
        inputs = parse_trace(trace(32, 0), INPUT_HEADER, input_trace=True)
        with patch("scripts.scoped_capture_bus_driver.run") as runner:
            for field, value in (("switch_closed", False), ("output_channels", list(reversed(OUTPUT_HEADER)))):
                wrong = json.loads(identity_bytes())
                wrong[field] = value
                with self.assertRaisesRegex(ValueError, "descriptor differs"):
                    predict(inputs, json.dumps(wrong).encode())
            runner.assert_not_called()
