"""Keep independent necessary current-budget bounds separate from physical bias."""
import json
from unittest import TestCase
from scripts.check_bmc115_current_budget import ROOT,ref
class BMC115CurrentBudgetTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc115-current-budget-1076.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["outside_graph_sum_count"],r["insufficient_base_feed_count"]),(162,162,81,54))
        for q in r["rows"]:
            w=ref(q["forced_sink_base_v"],q["forced_tail_delta_v"],q["forced_pnp_collector_v"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual_a"])),r["limit_a"])
        self.assertFalse(r["actual_BJT_current_split_and_physical_tail_equality_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
