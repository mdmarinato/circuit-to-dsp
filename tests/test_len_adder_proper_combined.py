import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from scripts.check_len_adder_proper_combined import evaluate_load,measure

ROOT=Path(__file__).resolve().parents[1]

class AdderProperCombinedTests(TestCase):
    def test_unreviewed_load_refused_before_reference_run(self):
        with patch("scripts.check_len_adder_proper_combined.BOUNDARIES",((4700,220000,8200),)),patch("scripts.check_len_adder_proper_combined.ac_responses") as reference:
            with self.assertRaisesRegex(ValueError,"Unreviewed load"):measure("M74","M72")
            reference.assert_not_called()
        with self.assertRaises(ValueError):evaluate_load({"status":"unstable"},[100])
    def test_proper_composition_holdout_preserves_frozen_failure(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-proper-combined-218.json").read_text())
        self.assertEqual((r["basis_cases"],r["AC_output_observations"]),(36,432))
        self.assertEqual(r["proper_impedance_scale_hz"],1000000)
        self.assertEqual(sum(v["frozen"]["pass"] for v in r["results"]),0)
        self.assertEqual(sum(v["proper_combined"]["pass"] for v in r["results"]),36)
        self.assertLess(max(v["proper_combined"]["max_gain_error_db"] for v in r["results"]),4e-7)
        self.assertLess(max(v["max_relation_abs_error"] for v in r["results"]),1e-14)
        self.assertTrue(all(v["load_stability"] in ("stable","identity") for v in r["results"]))
        self.assertFalse(r["whole_circuit_DSP_qualified"])
