import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_adder_combined_boundary import FREQS,BOUNDARIES
from scripts.check_len_adder_impedance_fit import TRAIN,HOLDOUT

ROOT=Path(__file__).resolve().parents[1]

class AdderCombinedBoundaryTests(TestCase):
    def test_actual_composed_holdout_retains_individual_model_refusals(self):
        self.assertFalse(set(FREQS)&(set(TRAIN)|set(HOLDOUT)))
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-combined-boundary-215.json").read_text())
        self.assertEqual((r["basis_cases"],r["AC_output_observations"]),(36,432))
        self.assertEqual([tuple(x) for x in r["boundaries"]],list(BOUNDARIES))
        for k,n in (("frozen",0),("source_only",30),("load_only",0),("combined",36)):
            self.assertEqual(sum(v[k]["pass"] for v in r["results"]),n)
        self.assertLess(max(v["combined"]["max_gain_error_db"] for v in r["results"]),2e-7)
        self.assertLess(max(v["combined"]["max_phase_error_deg"] for v in r["results"]),2e-8)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
