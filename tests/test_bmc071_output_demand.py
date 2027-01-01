"""Source current demand is not a guarantee of candidate Q output swing."""
import json
from unittest import TestCase
from scripts.check_bmc071_output_demand import ROOT,ref
class BMC071OutputDemandTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc071-output-demand-1135.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["table_point_demands_above_minimum"],r["no_12v_guarantee_cases"]),(24,24,18,6))
        for q in r["rows"]:
            w=ref(q["forced_Q_v"],q["imposed_LED_drop_v"],q["output_load_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual"])),r["limit"])
            if q["candidate_vdd_v"]==12:self.assertIsNone(q["demand_above_tabulated_minimum"])
            else:self.assertTrue(q["demand_above_tabulated_minimum"])
        self.assertFalse(r["actual_CD4001_output_swing_current_limit_feedback_input_leakage_and_LED_IV_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
