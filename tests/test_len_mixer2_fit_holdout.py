import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_mixer2_fit_holdout import qualified_fits,predict,FREQS,TRAIN,HOLDOUT
from scripts.check_len_mixer2_vendor_open import FRACTIONS
ROOT=Path(__file__).resolve().parents[1]
class Mixer2FitHoldoutTests(TestCase):
    def test_frozen_fit_includes_reverse_path_and_exact_patched_isolation(self):
        fits=qualified_fits()
        self.assertEqual(len(fits),72)
        self.assertFalse(set(FREQS)&(set(TRAIN)|set(HOLDOUT)))
        self.assertGreater(np.max(abs(predict(fits,12,(True,)*6,FRACTIONS[0],False,3,"out1"))),1e-8)
        np.testing.assert_array_equal(predict(fits,12,(True,)*6,FRACTIONS[0],True,3,"out1"),0)
        np.testing.assert_array_equal(predict(fits,12,(False,)*6,FRACTIONS[0],False,3,"out1"),0)

    def test_actual_independent_selected_mask_results(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-mixer2-fit-holdout-266.json").read_text())
        self.assertEqual((r["basis_cases"],r["AC_output_observations"],len(r["input_masks"])),(768,12288,16))
        a=[v for v in r["results"] if v["active"]];i=[v for v in r["results"] if not v["active"]]
        self.assertEqual((len(a),len(i)),(576,960))
        self.assertTrue(all(v["pass_holdout"] for v in a+i))
        self.assertLess(max(v["max_gain_error_db"] for v in a),.000172)
        self.assertLess(max(v["max_phase_error_deg"] for v in a),.00682)
        self.assertFalse(r["refitted"])
        self.assertFalse(r["all_input_masks_tested"])
        self.assertFalse(r["actual_detector_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
