import json
from collections import Counter
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_mixer2_signal_fit import fit,evaluate,TRAIN,HOLDOUT
ROOT=Path(__file__).resolve().parents[1]
class Mixer2SignalFitTests(TestCase):
    def test_normalization_does_not_erase_small_active_paths(self):
        f=np.array(TRAIN);h=1e-6/(1+1j*f/10000)
        p=fit(f,h,0,1)
        self.assertEqual(p["status"],"fit")
        np.testing.assert_allclose(evaluate(p,HOLDOUT),1e-6/(1+1j*np.asarray(HOLDOUT)/10000),atol=1e-16,rtol=1e-10)
        self.assertEqual(fit(f,h*1e-4,0,1)["status"],"inactive_training")

    def test_actual_disjoint_fit_preserves_reverse_paths_and_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-mixer2-signal-fit-265.json").read_text())
        self.assertFalse(set(r["training_hz"])&set(r["holdout_hz"]))
        self.assertEqual((r["basis_cases"],r["AC_output_observations"]),(48,2208))
        self.assertEqual(Counter(v["route"] for v in r["source"]),{"direct":48,"normal_forward":12,"normal_reverse":12})
        self.assertEqual(len(r["idle"]),24)
        self.assertTrue(all(v["pass"] for v in r["idle"]))
        for order,num in (([0,1],0),([1,2],48),([2,3],60),([3,4],72),([4,5],20),([5,6],0)):
            a=[v for v in r["results"] if v["order"]==order]
            self.assertEqual(len(a),72)
            self.assertEqual(sum(v["holdout_pass"] for v in a),num)
        self.assertTrue(all(v["fit"]["status"]=="rank_deficient" for v in r["results"] if v["order"]==[5,6]))
        self.assertFalse(r["refitted"])
        self.assertFalse(r["actual_detector_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
