"""A fitted analog reference never certifies the original macro or DSP."""
import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_buff_mult_fit import fit_one_pole,TRAIN,HOLDOUT,GAIN_LIMIT_DB,PHASE_LIMIT_DEG


class LenBuffMultFitTest(TestCase):
    def test_training_fit_and_reject_nonphysical(self):
        h=.999/(1+1j*np.asarray(TRAIN)/3e6)
        g,p=fit_one_pole(TRAIN,h)
        self.assertAlmostEqual(g,.999,places=12)
        self.assertAlmostEqual(p/3e6,1,places=12)
        with self.assertRaises(ValueError):fit_one_pole(TRAIN,[0,0,0])
        with self.assertRaises(ValueError):fit_one_pole(TRAIN,np.conj(h))

    def test_actual_holdout_receipt_and_scope(self):
        path=Path(__file__).resolve().parents[1]/"database/source-revision-audits/len-buff-mult-fit-192.json"
        r=json.loads(path.read_text())
        self.assertFalse(set(r["training_hz"])&set(r["holdout_hz"]))
        self.assertEqual(tuple(r["training_hz"]),TRAIN)
        self.assertEqual(tuple(r["holdout_hz"]),HOLDOUT)
        self.assertEqual((r["passed"],r["total"]),(12,12))
        for x in r["fits"]:
            self.assertLessEqual(x["max_holdout_gain_error_db"],GAIN_LIMIT_DB)
            self.assertLessEqual(x["max_holdout_phase_error_deg"],PHASE_LIMIT_DEG)
        self.assertFalse(r["original_vendor_model_qualified"])
        self.assertFalse(r["DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
