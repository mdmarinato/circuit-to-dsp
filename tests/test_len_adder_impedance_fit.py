import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_adder_impedance_fit import fit,evaluate,TRAIN,HOLDOUT,SCALE_HZ,ORDERS

ROOT=Path(__file__).resolve().parents[1]

class AdderImpedanceFitTests(TestCase):
    def test_fit_refuses_invalid_and_recovers_simple_series_impedance(self):
        f=np.asarray(TRAIN);z=.1+2j*f/SCALE_HZ
        r=fit(f,z,1,0)
        self.assertEqual(r["status"],"fit")
        np.testing.assert_allclose(evaluate(r,HOLDOUT),.1+2j*np.asarray(HOLDOUT)/SCALE_HZ,atol=1e-12)
        with self.assertRaises(ValueError):fit(f,np.full(len(f),np.nan),1,0)
        with self.assertRaises(ValueError):fit(f,z,4,3)
    def test_disjoint_actual_impedance_fit_preserves_polynomial_failures(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-impedance-fit-214.json").read_text())
        self.assertFalse(set(r["training_hz"])&set(r["heldout_hz"]))
        self.assertEqual(r["measured_AC_output_observations"],120)
        self.assertEqual(len(r["source_observations"]),4)
        self.assertEqual(len(r["results"]),16)
        for v in r["results"]:
            self.assertEqual(v["holdout_pass"],v["denominator_order"]>0)
            self.assertEqual(v["fit"]["status"],"fit")
            self.assertTrue(all(p[0]<0 for p in v["fit"]["normalized_poles"]))
        self.assertFalse(r["whole_circuit_DSP_qualified"])
