"""Actual native model binding using only synthetic input voltages."""
from decimal import Decimal, localcontext
from hashlib import sha256
import json
import unittest
from unittest.mock import patch

from scripts.scoped_capture_attenuverter import identity_bytes, predict
from scripts.scoped_capture_trace import parse_trace
from scripts.scoped_capture_score import parse_prediction


def trace(frames):
    with localcontext() as ctx:
        ctx.prec = 28
        return ("time_s,in1_v,in2_v\n" + "".join(
            f"{Decimal(i)/48000},{Decimal(i%11-5)/1000},{Decimal(i%7-3)/1000}\n"
            for i in range(frames))).encode()


class ScopedCaptureAttenuverterTests(unittest.TestCase):
    def test_actual_complete_native_input_and_identity(self):
        frames = 48000 + 4800 + 64
        inputs = parse_trace(trace(frames), ("in1", "in2"), input_trace=True)
        model = identity_bytes()
        data, result = predict(inputs, model)
        rows = parse_prediction(data, ("out1", "out2"), frames)
        self.assertEqual(len(rows), frames)
        self.assertTrue(any(row[0] and row[1] for row in rows[100:]))
        self.assertEqual(result["model_sha256"], sha256(model).hexdigest())
        self.assertEqual(result["timestamped_input_sha256"], inputs.sha256)
        self.assertEqual(result["runner_input_sha256"], sha256(inputs.runner_csv()).hexdigest())
        self.assertEqual(result["prediction_sha256"], sha256(data).hexdigest())
        self.assertEqual(result["model_delay_samples"], 64)
        self.assertTrue(result["prediction_model_bound"])
        self.assertFalse(result["hardware_verified"])

    def test_actual_runner_output_tamper_refused(self):
        from scripts.run_scoped_attenuverter import run
        a = parse_trace(trace(256), ("in1", "in2"), input_trace=True)
        def mutated(*args):
            result = run(*args)
            output = args[-1] / "output.csv"
            output.write_bytes(output.read_bytes() + b"0,0\n")
            return result
        with patch("scripts.scoped_capture_attenuverter.run", side_effect=mutated):
            with self.assertRaisesRegex(ValueError, "identity differs"):
                predict(a, identity_bytes())

    def test_descriptor_mutation_refuses_before_native_execution(self):
        a = parse_trace(trace(32), ("in1", "in2"), input_trace=True)
        model = json.loads(identity_bytes())
        model["gain_resistance_fractions"] = [.9, .1]
        with patch("scripts.scoped_capture_attenuverter.run") as runner:
            with self.assertRaisesRegex(ValueError, "descriptor differs"):
                predict(a, json.dumps(model).encode())
            runner.assert_not_called()


if __name__ == "__main__":
    unittest.main()
