"""Synthetic numerical scorer controls; never claim physical provenance."""
from decimal import Decimal
from fractions import Fraction
import unittest

from scripts.scoped_capture_trace import parse_trace
from scripts.scoped_capture_score import ScoreWindow, score_window, runner_number


class ScopedCaptureScoreTests(unittest.TestCase):
    lanes = ("out1", "out2")

    def setUp(self):
        # Deliberately distinct lanes, different explicit transport/model delays.
        # Physical data is NOT involved.
        self.frames = 100
        self.window = ScoreWindow(16, 16, 2, 64)
        v = lambda k: (Decimal(k % 11) / 100, Decimal(-(k % 7)) / 100)
        self.measured = b"time_s,out1_v,out2_v\n" + b"".join(
            f"{Decimal(i)/48000},{v(i-2)[0]},{v(i-2)[1]}\n".encode()
            for i in range(self.frames))
        self.pred = b"out1,out2\n" + b"".join(
            f"{v(i-64)[0]},{v(i-64)[1]}\n".encode() for i in range(self.frames))
        self.output = parse_trace(self.measured, self.lanes)
        self.limits = dict.fromkeys(self.lanes, Fraction(1, 1000))
        self.uncertainties = dict.fromkeys(self.lanes, Fraction(1, 10000))

    def score(self, **kwargs):
        args = dict(output=self.output, prediction=self.pred, window=self.window,
                    limits=self.limits, uncertainties=self.uncertainties)
        args.update(kwargs)
        return score_window(**args)

    def test_tiny_runner_decimal_is_not_coerced_to_zero(self):
        token = "4.9406564584124654e-324"
        self.assertGreater(runner_number(token), 0)
        self.assertEqual(runner_number(token), Fraction(Decimal(token)))
        for text in ("1e-9999", "1e309", "0.123456789012345678", "nan"):
            with self.assertRaises(ValueError):
                runner_number(text)

    def test_exact_window_and_distinct_locked_delays(self):
        r = self.score()
        self.assertEqual(["matched", "matched"],
                         [v["voltage_verdict"] for v in r["lanes"].values()])
        self.assertEqual((2, 64, 100), (r["transport_delay_samples"], r["model_delay_samples"], r["frames"]))
        for key in ("hardware_verified", "fit_verified", "independence_verified", "prediction_model_bound"):
            self.assertFalse(r[key])
        for changed in (ScoreWindow(16, 16, 3, 64), ScoreWindow(16, 16, 2, 63)):
            self.assertIn("outside", [x["voltage_verdict"] for x in self.score(window=changed)["lanes"].values()])

    def test_swapped_values_and_swapped_names(self):
        rows = self.pred.splitlines()
        swapped = rows[:1] + [b",".join(row.split(b",")[::-1]) for row in rows[1:]]
        r = self.score(prediction=b"\n".join(swapped) + b"\n")
        self.assertEqual(["outside", "outside"], [v["voltage_verdict"] for v in r["lanes"].values()])
        with self.assertRaisesRegex(ValueError, "header differs"):
            self.score(prediction=self.pred.replace(b"out1,out2", b"out2,out1"))
        with self.assertRaisesRegex(ValueError, "frame count"):
            self.score(prediction=b"\n".join(rows[:-1]))

    def test_no_window_or_limit_inference(self):
        for window in (ScoreWindow(48, 16, 2, 64), ScoreWindow(0, 0, 2, 64),
                       ScoreWindow(16, 16, -1, 64), ScoreWindow(True, 16, 2, 64)):
            with self.assertRaises(ValueError):
                self.score(window=window)
        with self.assertRaisesRegex(ValueError, "one declared"):
            self.score(limits={"out1": Fraction(1, 1000)})
        # Uncertainty alone can make a zero-error score indeterminate.
        r = self.score(uncertainties=dict.fromkeys(self.lanes, Fraction(1, 100)))
        self.assertEqual(["indeterminate", "indeterminate"],
                         [v["voltage_verdict"] for v in r["lanes"].values()])


if __name__ == "__main__":
    unittest.main()
