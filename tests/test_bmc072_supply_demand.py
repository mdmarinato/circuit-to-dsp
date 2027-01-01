"""Do not count omitted IC currents as zero regulator load guarantee."""
import json
from unittest import TestCase
from scripts.check_bmc072_supply_demand import ROOT,reference
class BMC072SupplyDemandTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc072-supply-demand-1152.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(288,288))
        for q in r["rows"]:
            w=reference(q["input_bits"],q["output_bits"],q["terminal_load_each_ohm"])
            self.assertLessEqual(abs(q["forced_branch_current_a"]-w),r["limit_a"])
        self.assertAlmostEqual(r["max_branch_current_a"],.01944950495049505)
        self.assertTrue(r["IC_quiescent_dynamic_current_regulator_ground_current_and_actual_output_levels_excluded"])
        self.assertFalse(r["actual_regulator_load_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
