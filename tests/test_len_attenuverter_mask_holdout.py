import itertools
import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_attenuverter_mask_holdout import qualified_fits,predict,FREQS,FRACTIONS
from scripts.check_len_attenuverter_signal_fit import TRAIN,HOLDOUT

ROOT=Path(__file__).resolve().parents[1]

class AttenuverterMaskHoldoutTests(TestCase):
    def test_frozen_basis_respects_normals_and_cross_channel(self):
        f=qualified_fits()
        self.assertFalse(set(FREQS)&(set(TRAIN)|set(HOLDOUT)))
        np.testing.assert_array_equal(predict(f,12,(False,False,False),FRACTIONS[0],1),0)
        patched=predict(f,12,(True,True,True),FRACTIONS[0],1)
        self.assertTrue(np.all(patched[:,1]==0))
        normal=predict(f,12,(True,False,False),FRACTIONS[0],1)
        self.assertGreater(float(np.max(abs(normal[:,1]))),.1)
    def test_actual_exhaustive_mask_holdout_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-mask-holdout-234.json").read_text())
        self.assertEqual((r["basis_cases"],r["AC_output_observations"]),(96,1536))
        self.assertEqual(len(r["results"]),192)
        keys={(v["rail_v"],tuple(v["mask"]),tuple(v["gain_fraction"]),v["driver"],v["output"]) for v in r["results"]}
        self.assertEqual(keys,set(itertools.product((12,15),itertools.product((False,True),repeat=3),FRACTIONS,(1,2),(1,2))))
        self.assertEqual(sum(v["active"] for v in r["results"]),66)
        self.assertTrue(all(v["pass_holdout"] for v in r["results"]))
        self.assertFalse(r["whole_circuit_DSP_qualified"])
