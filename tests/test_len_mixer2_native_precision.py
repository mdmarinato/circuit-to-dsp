import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_mixer2_native_precision import widen, capture

ROOT = Path(__file__).resolve().parents[1]
RECEIPTS = ROOT / "database/source-revision-audits"


class Mixer2NativePrecisionTests(TestCase):
    def test_widening_keeps_binary32_literal_control_separate(self):
        code = "float x = -0.123456789012f + 1.0e-9f; float helper_float = x;"
        self.assertEqual(widen(code, True),
                         "double x = -0.123456789012f + 1.0e-9f; double helper_float = x;")
        self.assertEqual(widen(code, False),
                         "double x = -0.123456789012 + 1.0e-9; double helper_float = x;")

    def test_actual_compiled_capture_preserves_binary32_replay(self):
        source = """fun route(x0:real,x1:real,x2:real,x3:real,x4:real,x5:real) {
          mem a; val y = 0.123456789012 * x0 + a; a = 0.9 * y;
          return (y, x5); }
        fun process(x:real):real { val (a,b)=route(x,0.,0.,0.,0.,0.); return a; }
        fun noteOn(note:int, velocity:int, channel:int) {}
        fun noteOff(note:int, channel:int) {}
        fun controlChange(control:int, value:int, channel:int) {}"""
        traces, hashes = capture(source, n=16)
        np.testing.assert_array_equal(traces["native_float"], traces["native_decimal9"].astype(np.float32).astype(float))
        self.assertNotEqual(traces["wide_float_literals"][0, 0, 0], traces["wide_decimal_literals"][0, 0, 0])
        self.assertEqual(len({v["circuit.cpp"] for v in hashes.values()}), 3)
        self.assertEqual(traces["native_float"][5, 0, 1], 1.)

    def test_all_old_decimal_refusals_reproduced_and_exact_transport_separate(self):
        r = json.loads((RECEIPTS / "len-mixer2-native-precision-272.json").read_text())
        old = json.loads((RECEIPTS / "len-mixer2-nominal-discrete-271.json").read_text())
        self.assertEqual(len(r["hosts"]), 8)
        self.assertEqual(len(r["observations"]), 672)
        for a, b in zip(old["observations"], r["observations"]):
            for key in ("rail_v", "pot_resistance_fractions", "output1_patched", "driver", "port", "active", "hz"):
                self.assertEqual(a[key], b[key])
            self.assertEqual(a["native"], b["native_decimal9"])
        for name, count in (("native_decimal9", 492), ("native_float", 493),
                            ("wide_float_literals", 504), ("wide_decimal_literals", 504)):
            a = [v[name] for v in r["observations"] if v["active"]]
            i = [v[name] for v in r["observations"] if not v["active"]]
            self.assertEqual((len(a), len(i)), (504, 168))
            self.assertEqual(sum(v["pass"] for v in a), count)
            self.assertTrue(all(v["pass"] for v in i))
        self.assertFalse(r["refit"])
        self.assertFalse(r["causal_host_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
