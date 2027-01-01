"""Retain the optional capacitor uncertainty and candidate high-frequency refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_cgs304_summer_tl072 import ROOT

class CGS304SummerTL072Test(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/cgs304-summer-tl072-653.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"146c484d8a9a04567c1e3d43c7c899a695f19323448d6af6ae15321ffa9fd5e9")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["passes"],r["null_cases"],r["null_passes"]),(288,204,36,36))
        self.assertEqual({v["frequency_Hz"]for v in r["rows"]if not v["pass"]},{20000,40000,60000})
        self.assertGreater(r["optional_cap_sensitivity_V_per_V"]["20000"],.5)
        self.assertIsNone(r["actual_optional_population"])
        self.assertFalse(r["actual_TL072_grade_and_optional_population_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
