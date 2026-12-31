import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_adder_proper_impedance import fit,evaluate,TRAIN,HOLDOUT,SCALE_HZ

ROOT=Path(__file__).resolve().parents[1]

class AdderProperImpedanceTests(TestCase):
    def test_proper_model_simple_known_rational(self):
        s=1j*np.asarray(TRAIN)/SCALE_HZ
        r=fit(TRAIN,(.2+4*s)/(1+2*s),1)
        self.assertEqual(r["status"],"fit")
        h=1j*np.asarray(HOLDOUT)/SCALE_HZ
        np.testing.assert_allclose(evaluate(r,HOLDOUT),(.2+4*h)/(1+2*h),atol=1e-12)
        with self.assertRaises(ValueError):fit(TRAIN,np.zeros(len(TRAIN)),5)
    def test_extended_actual_fit_and_stability_are_separate(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-proper-impedance-217.json").read_text())
        self.assertFalse(set(r["training_hz"])&set(r["heldout_hz"]))
        self.assertEqual(r["measured_AC_outputs"],240)
        self.assertEqual(len(r["results"]),16)
        for v in r["results"]:
            self.assertTrue(v["all_loads_stable"])
            self.assertEqual(v["holdout_pass"],v["order"]==4)
            self.assertEqual(v["qualified_for_discrete_study"],v["order"]==4)
            if v["order"]==4:
                self.assertLess(v["max_absolute_error_ohm"],.00032)
                self.assertLess(v["max_audio_error_ohm"],.0000033)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
