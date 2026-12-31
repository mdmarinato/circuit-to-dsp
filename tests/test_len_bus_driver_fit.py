import json
from pathlib import Path
from unittest import TestCase

ROOT=Path(__file__).resolve().parents[1]

class BusDriverFitTests(TestCase):
    def test_actual_disjoint_fit_and_rank_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-bus-driver-fit-248.json").read_text())
        self.assertFalse(set(r["training_hz"])&set(r["holdout_hz"]))
        self.assertEqual((r["basis_cases"],r["AC_output_observations"],len(r["source"]),len(r["idle"])),(16,1632,32,32))
        for order,passed in (([0,1],32),([1,2],32),([2,3],0),([3,4],0)):
            a=[v for v in r["results"] if v["order"]==order]
            self.assertEqual((len(a),sum(v["holdout_pass"] for v in a)),(32,passed))
            if not passed:self.assertTrue(all(v["fit"]["status"]=="rank_deficient" for v in a))
        self.assertTrue(all(v["pass"] for v in r["idle"]))
        self.assertEqual(len(r["bus_switch"]),16)
        self.assertTrue(all(v["pass"] and v["max_bus_port_residual_v"]==0 for v in r["bus_switch"]))
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["actual_vendor_model_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
