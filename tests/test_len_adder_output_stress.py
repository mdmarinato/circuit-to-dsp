import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_adder_output_stress import STRESS_LOADS
from scripts.check_len_adder_output_loading import HOLDOUT_LOADS

ROOT=Path(__file__).resolve().parents[1]

class AdderOutputStressTests(TestCase):
    def test_disjoint_stress_preserves_frozen_refusals(self):
        self.assertFalse(set(STRESS_LOADS)&set(HOLDOUT_LOADS))
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-output-stress-213.json").read_text())
        self.assertEqual((r["basis_cases"],r["AC_output_observations"]),(36,504))
        for b,expected in zip(r["stress_loads_ohm"],(0,6,6)):
            cases=[v for v in r["results"] if v["loads_ohm"]==b]
            self.assertEqual(len(cases),12)
            self.assertEqual(sum(v["frozen"]["pass"] for v in cases),expected)
            self.assertTrue(all(v["corrected"]["pass"] for v in cases))
            self.assertLess(max(v["corrected"]["max_gain_error_db"] for v in cases),3e-12)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
