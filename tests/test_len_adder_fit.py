import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_adder_fit import fit,evaluate,TRAIN,HOLDOUT,SCALE_HZ

ROOT=Path(__file__).resolve().parents[1]

class AdderFitTests(TestCase):
    def test_real_fit_and_unstable_refusal(self):
        f=np.asarray(TRAIN); s=1j*f/SCALE_HZ
        good=fit(f,.9/(1+.1*s),0,1)
        self.assertEqual(good["status"],"fit")
        np.testing.assert_allclose(evaluate(good,HOLDOUT),.9/(1+.1j*np.asarray(HOLDOUT)/SCALE_HZ),rtol=1e-12)
        bad=fit(f,.9/(1-.1*s),0,1)
        self.assertEqual(bad["status"],"unstable_or_order_loss")
        with self.assertRaises(ValueError):evaluate(bad,HOLDOUT)
        with self.assertRaises(ValueError):fit(f,np.zeros(len(f)),0,1)
    def test_fixed_actual_source_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-fit-204.json").read_text())
        self.assertFalse(set(r["training_hz"])&set(r["heldout_hz"]))
        self.assertEqual(r["measured_AC_outputs"],360)
        self.assertEqual((r["total"],r["passed"]),(24,12))
        self.assertEqual(len({(v["rail_v"],v["driver"],v["denominator_order"]) for v in r["results"]}),24)
        for v in r["results"]:
            self.assertEqual(v["holdout_pass"],v["denominator_order"]==3)
            self.assertEqual(v["fit"]["status"],"fit")
            self.assertTrue(all(p[0]<0 for p in v["fit"]["normalized_poles"]))
            if v["holdout_pass"]:
                self.assertLess(v["max_holdout_gain_error_db"],1e-8)
                self.assertLess(v["max_holdout_phase_error_deg"],1e-8)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["original_vendor_model_qualified"])
