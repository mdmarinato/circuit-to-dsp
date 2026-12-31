"""Synthetic transport controls only; no physical capture is claimed."""
from decimal import Decimal, localcontext
from fractions import Fraction
import unittest

from scripts.scoped_capture_trace import parse_trace, validate_shared_grid


def synthetic(lanes, frames, shift=0, values=None):
    with localcontext() as ctx:
        ctx.prec = 28
        header = "time_s," + ",".join(lane + "_v" for lane in lanes) + "\n"
        values = values or tuple(".01" for _ in lanes)
        return (header + "".join(
            f"{Decimal(i + shift) / Decimal(48000)}," + ",".join(values) + "\n"
            for i in range(frames))).encode("ascii")


class ScopedCaptureTraceTests(unittest.TestCase):
    def grid(self, inputs, outputs, **changes):
        kw = dict(rate=48000, clock_limit=Fraction(1, 10**12),
                  clock_uncertainty=Fraction(1, 10**13))
        kw.update(changes)
        return validate_shared_grid(inputs, outputs, **kw)

    def test_full_warmup_transport_keeps_original_values_and_all_frames(self):
        ins = ("in1", "in2")
        outs = ("out1", "out2")
        count = 48000 + 4800
        a = parse_trace(synthetic(ins, count, values=("-0.0", "1e-2")), ins, input_trace=True)
        b = parse_trace(synthetic(outs, count), outs)
        self.assertLess(self.grid(a, b), Fraction(1, 10**20))
        rows = a.runner_csv().splitlines()
        self.assertEqual(count + 1, len(rows))
        self.assertEqual(b"in1,in2", rows[0])
        self.assertEqual(b"-0.0,1e-2", rows[1])
        self.assertEqual(rows[1], rows[-1])

    def test_refuse_lane_order_missing_and_bad_values(self):
        lanes = ("in1", "in2")
        for raw in (synthetic(lanes[::-1], 3), synthetic(("in1",), 3),
                    synthetic(lanes, 3, values=(".101", "0")),
                    synthetic(lanes, 3, values=("nan", "0"))):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_trace(raw, lanes, input_trace=True)
        with self.assertRaises(ValueError):
            parse_trace(synthetic(lanes, 3), ("in1", "IN1"))

    def test_refuse_shift_nonascending_clock_and_rate_changes(self):
        a = parse_trace(synthetic(("in1",), 3), ("in1",), input_trace=True)
        b = parse_trace(synthetic(("out1",), 3, shift=1), ("out1",))
        with self.assertRaisesRegex(ValueError, "grids differ"):
            self.grid(a, b)
        b = parse_trace(synthetic(("out1",), 3), ("out1",))
        with self.assertRaisesRegex(ValueError, "48000"):
            self.grid(a, b, rate=44100)
        with self.assertRaisesRegex(ValueError, "clock bounds"):
            self.grid(a, b, clock_limit=Fraction(1, 48000))
        raw_i = b"time_s,in1_v\n0,0\n.00002,0\n.00006,0\n"
        raw_o = raw_i.replace(b"in1_v", b"out1_v")
        with self.assertRaisesRegex(ValueError, "clock exceeds"):
            self.grid(parse_trace(raw_i, ("in1",)), parse_trace(raw_o, ("out1",)))
        with self.assertRaisesRegex(ValueError, "nonascending"):
            parse_trace(b"time_s,in1_v\n0,0\n0,0\n", ("in1",))


if __name__ == "__main__":
    unittest.main()
