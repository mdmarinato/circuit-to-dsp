"""A candidate amplifier test cannot override earlier numerical refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_phrsr_dac_output_tl072 import ROOT

class SuperPHRSRDACOutputTL072Test(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-phrsr-dac-output-tl072-643.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"02de74bdc213f90ed94c52233bd6431d408a4a0c5f4bf4f79b6b7ff70cdd59d5")
        r=json.loads(raw)
        self.assertEqual((r["dc_cases"],r["dc_passes"],r["ac_cases"],r["ac_passes"]),(27,27,81,80))
        self.assertEqual(r["prior_ideal_numerical_refusals_preserved"],24)
        failed=[v for v in r["ac_rows"]if not v["pass"]]
        self.assertEqual(len(failed),1)
        self.assertEqual((failed[0]["visible_path"],failed[0]["frequency_Hz"],failed[0]["hypothetical_output_load_ohm"]),("CLK",60000,10000.))
        self.assertGreater(r["missing_feedback_cap_delta_V_per_V"],.1)
        self.assertFalse(r["actual_TL072D_grade_DAC_and_LED_load_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
