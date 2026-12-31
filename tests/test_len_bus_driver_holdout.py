import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_bus_driver_holdout import qualified_fits,predict,FREQS,TRAIN,HOLDOUT

ROOT=Path(__file__).resolve().parents[1]

class BusDriverHoldoutTests(TestCase):
    def test_frozen_independent_outputs_and_isolation(self):
        fits=qualified_fits()
        self.assertEqual(len(fits),64)
        self.assertFalse(set(FREQS)&(set(TRAIN)|set(HOLDOUT)))
        y=predict(fits,12,(True,True),False,0,1000,(1,2),FREQS)
        self.assertGreater(np.max(abs(y[:,1])),.9)
        np.testing.assert_array_equal(y[:,2:],0)
        y=predict(fits,12,(True,True),True,0,1000,(1,2),FREQS)
        np.testing.assert_array_equal(y[:,4],y[:,1])
        np.testing.assert_array_equal(y[:,5],0)
        np.testing.assert_array_equal(predict(fits,12,(False,True),True,0,1000,(1,2),FREQS),0)

    def test_actual_all_fixed_mask_reference_holdout(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-bus-driver-holdout-249.json").read_text())
        self.assertEqual((r["basis_cases"],r["AC_output_observations"]),(64,3072))
        for order in ([0,1],[1,2]):
            a=[v for v in r["results"] if v["order"]==order and v["active"]]
            i=[v for v in r["results"] if v["order"]==order and not v["active"]]
            self.assertEqual((len(a),len(i)),(80,304))
            self.assertTrue(all(v["pass_holdout"] for v in a+i))
        self.assertFalse(r["refitted"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["actual_vendor_model_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
