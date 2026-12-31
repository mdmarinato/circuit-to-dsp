import json
from pathlib import Path
from unittest import TestCase
ROOT = Path(__file__).resolve().parents[1]
RECEIPTS = ROOT / "database/source-revision-audits"


class Mixer2OutputFloorTests(TestCase):
    def test_wide_capture_reproduces_previous_then_rounds_only_outputs(self):
        r = json.loads((RECEIPTS / "len-mixer2-output-floor-274.json").read_text())
        baseline = json.loads((RECEIPTS / "len-mixer2-native-precision-272.json").read_text())
        self.assertEqual(len(r["hosts"]), 8)
        self.assertEqual(len(r["observations"]), 672)
        for a, b in zip(baseline["observations"], r["observations"]):
            for key in ("rail_v", "pot_resistance_fractions", "output1_patched", "driver", "port", "active", "hz"):
                self.assertEqual(a[key], b[key])
            for name in ("wide_float_literals", "wide_decimal_literals"):
                self.assertEqual(a[name], b[name])
        for name, count in (("wide_float_literals", 486), ("wide_decimal_literals", 495)):
            self.assertTrue(all(v[name]["pass"] for v in r["observations"]))
            bad = [v for v in r["observations"] if not v[name+"_rounded"]["pass"]]
            self.assertEqual(len(bad), 504-count)
            self.assertTrue(all(v["active"] and v["port"] == "out1" and
                                not v["output1_patched"] and v["driver"] >= 3 for v in bad))
        self.assertFalse(r["refit"])
        self.assertFalse(r["causal_host_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
