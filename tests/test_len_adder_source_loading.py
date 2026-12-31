import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_adder_source_loading import correction

ROOT=Path(__file__).resolve().parents[1]

class AdderSourceLoadingTests(TestCase):
    def test_source_resistor_correction_from_actual_bias(self):
        self.assertEqual(correction(1000),1)
        self.assertAlmostEqual(correction(330),1001000/1000330)
        self.assertAlmostEqual(correction(33000),1001000/1033000)
        for v in (-1,0,float("nan"),float("inf"),True):
            with self.assertRaises(ValueError):correction(v)
    def test_actual_heldout_source_refusal_and_correction(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-source-loading-211.json").read_text())
        self.assertEqual(r["unseen_holdout_sources_ohm"],[330,3300,33000])
        self.assertEqual((r["basis_cases"],r["AC_output_observations"]),(36,504))
        for v in r["results"]:
            self.assertFalse(v["frozen"]["pass"])
            self.assertTrue(v["corrected"]["pass"])
            self.assertLess(v["corrected"]["max_gain_error_db"],3e-7)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
