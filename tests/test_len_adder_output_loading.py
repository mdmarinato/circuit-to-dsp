import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_adder_output_loading import correction,injection

ROOT=Path(__file__).resolve().parents[1]

class AdderOutputLoadingTests(TestCase):
    def test_loaded_impedance_correction_sign_and_boundary(self):
        z=np.array([1+2j,3+4j])
        np.testing.assert_allclose(correction(z,1000,1000),np.ones(2))
        np.testing.assert_allclose(correction(z,1000,500),1/(1+z*.001))
        with self.assertRaises(ValueError):correction(z,1000,0)
        with self.assertRaises(ValueError):correction([-1000],1000,500)
        with self.assertRaises(ValueError):injection("M74","M72",12,3)
        p=injection("M74","M72",12,1);n=injection("M74","M72",12,1,-1)
        self.assertIn("IINJECT 0 out1 AC 1",p)
        self.assertIn("IINJECT out1 0 AC 1",n)
        self.assertIn("VS1 s1 0 AC 0",p)
    def test_injected_impedance_and_heldout_load_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-output-loading-212.json").read_text())
        self.assertEqual((r["injection_AC_output_observations"],r["holdout_AC_output_observations"]),(112,504))
        self.assertEqual((len(r["impedance"]),r["basis_cases"]),(4,36))
        for v in r["impedance"]:
            self.assertEqual(v["sign_control_max_v"],0)
            self.assertEqual(v["cross_port_max_v"],0)
        for v in r["results"]:
            self.assertTrue(v["frozen"]["pass"])
            self.assertTrue(v["corrected"]["pass"])
            self.assertLess(v["corrected"]["max_gain_error_db"],3e-12)
            self.assertLess(v["corrected"]["max_phase_error_deg"],1e-12)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
