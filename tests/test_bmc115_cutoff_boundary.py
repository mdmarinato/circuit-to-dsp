"""Do not relocate the source 1 kΩ resistor by assumption."""
import json
from unittest import TestCase
from scripts.check_bmc115_cutoff_boundary import ROOT,reference
class BMC115CutoffBoundaryTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc115-cutoff-boundary-1066.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(108,108))
        self.assertGreater(r["max_alternative_sum_difference_v"],7.9)
        for q in r["rows"]:
            w=reference(q["electrical_fractions"],q["imposed_cv_v"],q["imposed_base_injection_a"],q["alternative"]=="prose_1k_shunt")
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual_v"])),r["limit_v"])
        self.assertTrue(r["drawing_1k_PNP_collector_not_base"])
        self.assertFalse(r["actual_fitted_PNP_base_current_topology_and_ladder_bias_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
