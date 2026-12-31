import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_mixer2_nominal_numerator import candidate
ROOT=Path(__file__).resolve().parents[1]
class Mixer2NominalNumeratorTests(TestCase):
    def test_actual_stable_frozen_denominator_and_nominal_holdouts(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-mixer2-nominal-numerator-270.json").read_text())
        self.assertEqual(r["actual_independent_AC_observations"],672)
        self.assertFalse(set(r["training_hz"])&set(r["independent_hz"]))
        self.assertFalse(set(r["holdout_hz"])&set(r["independent_hz"]))
        for rate,order,hold,ind in ((48000,3,0,0),(48000,4,0,0),(384000,3,60,48),(384000,4,72,72)):
            a=[v for v in r["results"] if (v["rate"],v["numerator_order"])==(rate,order)]
            self.assertEqual((len(a),sum(v["holdout"]["pass"] for v in a),sum(v["independent"]["pass"] for v in a)),(72,hold,ind))
            self.assertTrue(all(not v["fit"]["denominator_changed"] for v in a))
        chosen=[v for v in r["results"] if v["rate"]==384000 and v["numerator_order"]==4]
        self.assertLess(max(v["independent"]["max_db"] for v in chosen),.000466)
        self.assertLess(max(v["independent"]["max_deg"] for v in chosen),.001654)
        self.assertFalse(r["compiled_host_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with self.assertRaises(ValueError):candidate([100],[1.],[1,0,0,0,-1],384000,4)
