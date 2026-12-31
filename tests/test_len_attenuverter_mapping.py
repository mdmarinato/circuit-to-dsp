import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_attenuverter_mapping import minimax,ordinary,UPPER,HOLDOUT,CONTROLS

ROOT=Path(__file__).resolve().parents[1]

class AttenuverterMappingTests(TestCase):
    def test_domain_only_equal_extrema(self):
        c,f,upper,lower=minimax()
        self.assertGreater(c,UPPER/ordinary(UPPER))
        self.assertLess(c,1)
        self.assertEqual(upper,-lower)
        self.assertLess(upper,45)
        for hz in range(0,UPPER+1,10):
            self.assertLessEqual(abs(c*ordinary(hz)-hz),upper+1e-10)
        self.assertGreater(ordinary(UPPER)-UPPER,180)
        self.assertFalse(set(HOLDOUT)&set(CONTROLS))

    def test_actual_nominal_spice_population_and_no_regression(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-mapping-242.json").read_text())
        rows=r["observations"]
        self.assertEqual(len(rows),2112)
        for label,active,n,ordinary_pass in (("control",True,198,196),("control",False,378,378),
                                             ("holdout",True,528,528),("holdout",False,1008,1008)):
            a=[v for v in rows if v["set"]==label and v["active"]==active]
            self.assertEqual((len(a),sum(v["ordinary"]["pass"] for v in a)),(n,ordinary_pass))
            self.assertTrue(all(v["minimax"]["pass"] for v in a))
        self.assertTrue(r["frozen_fit"])
        self.assertFalse(r["compiled_host_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["actual_reference_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
