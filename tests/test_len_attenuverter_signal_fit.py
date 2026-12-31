import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_attenuverter_signal_fit import fit,evaluate,TRAIN,HOLDOUT,SCALE_HZ

ROOT=Path(__file__).resolve().parents[1]

class AttenuverterSignalFitTests(TestCase):
    def test_fit_rejects_invalid_and_recovers_known_signed_pole(self):
        s=1j*np.asarray(TRAIN)/SCALE_HZ
        r=fit(TRAIN,-1.2/(1+.2*s),0,1)
        self.assertEqual(r["status"],"fit")
        expected=-1.2/(1+.2j*np.asarray(HOLDOUT)/SCALE_HZ)
        np.testing.assert_allclose(evaluate(r,HOLDOUT),expected,atol=1e-12)
        with self.assertRaises(ValueError):fit(TRAIN,np.zeros(len(TRAIN)),0,1)
    def test_actual_disjoint_reference_fit_and_rank_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-signal-fit-233.json").read_text())
        self.assertFalse(set(r["training_hz"])&set(r["holdout_hz"]))
        self.assertEqual((r["AC_output_observations"],len(r["source"]),len(r["idle"])),(816,30,18))
        self.assertEqual(len(r["results"]),120)
        for n,d,passes,deficient in ((0,1,0,0),(1,2,30,0),(2,3,30,0),(3,4,6,24)):
            rows=[v for v in r["results"] if (v["numerator_order"],v["denominator_order"])==(n,d)]
            self.assertEqual(sum(v["holdout_pass"] for v in rows),passes)
            self.assertEqual(sum(v["fit"]["status"]=="rank_deficient" for v in rows),deficient)
        self.assertLess(max(v["max_idle_v"] for v in r["idle"]),1e-8)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
