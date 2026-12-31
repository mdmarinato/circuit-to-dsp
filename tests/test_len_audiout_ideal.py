import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_audiout_ideal import expected,FRACTIONS,LOADS

ROOT=Path(__file__).resolve().parents[1]


class AudioutIdealTests(TestCase):
    def test_original_normal_and_balanced_polarity_in_ideal_bench(self):
        v=expected((True,False),FRACTIONS[0],0,LOADS[0])
        np.testing.assert_array_equal(v[:,0],v[:,1])
        np.testing.assert_array_equal(v[:,2],v[:,3])
        np.testing.assert_allclose(v[:,8],-v[:,9],atol=1e-15)
        np.testing.assert_allclose(v[:,10],-v[:,11],atol=1e-15)
        w=expected((True,True),FRACTIONS[0],0,LOADS[0])
        self.assertTrue(np.all(w[:,1]==0))
        self.assertTrue(np.all(w[:,13]==0))

    def test_actual_ideal_ac_probe_controls(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-audiout-ideal-284.json").read_text())
        self.assertEqual((r["basis_cases"],r["passed"],r["AC_probe_observations"]),(32,32,3360))
        self.assertLess(r["max_error_v"],r["limit_v"])
        self.assertEqual(len(r["negative_controls"]),4)
        self.assertTrue(all(x["refused"] for x in r["negative_controls"]))
        self.assertFalse(r["actual_amplifiers_qualified"])
        self.assertFalse(r["actual_headphone_drive_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
