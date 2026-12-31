import json
from pathlib import Path
from unittest import TestCase
ROOT=Path(__file__).resolve().parents[1]
RECEIPTS=ROOT/"database/source-revision-audits"


class Mixer2Binary32BoundaryTests(TestCase):
    def test_raw_boundary_and_separate_leakage_diagnostic(self):
        r=json.loads((RECEIPTS/"len-mixer2-binary32-boundary-280.json").read_text())
        self.assertEqual(r["input_sample_format"],"nearest_binary32_widened_exactly")
        self.assertEqual(len(r["hosts"]),8)
        self.assertEqual(len(r["observations"]),192)
        self.assertEqual(sum(v["active"] for v in r["observations"]),144)
        self.assertGreater(r["max_other_input_tone_v"],1e-12)
        self.assertLess(r["max_other_input_tone_v"],1.15e-10)
        for name,raw,corrected in (("wide_float_literals",(127,129),(130,130)),
                                    ("wide_decimal_literals",(120,120),(128,127))):
            for crit,n,m in zip(("absolute","wire_relative"),raw,corrected):
                for mode in ("wide","internal_feedback"):
                    self.assertEqual(sum(v[f"{name}_{mode}_raw_{crit}"]["pass"] for v in r["observations"] if v["active"]),122)
                    self.assertTrue(all(v[f"{name}_{mode}_leakage_corrected_{crit}"]["pass"] for v in r["observations"]))
                self.assertEqual(sum(v[f"{name}_external_feedback_raw_{crit}"]["pass"] for v in r["observations"] if v["active"]),n)
                self.assertEqual(sum(v[f"{name}_external_feedback_leakage_corrected_{crit}"]["pass"] for v in r["observations"] if v["active"]),m)
        for v in r["observations"]:
            for name in ("wide_float_literals","wide_decimal_literals"):
                for mode in ("wide","internal_feedback","external_feedback"):
                    self.assertTrue(v[f"{name}_{mode}_solo_absolute"]["pass"])
        self.assertFalse(r["refit"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
