"""Force only the emitter/control boundary; retain rail and nonpositive cases."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc109_tail_budget import ROOT,reference
class BMC109TailBudgetTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc109-tail-budget-1011.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f36a58f407af4329ae366042ab0cfa3725802b8dd77291eb02208b31b4f30adc")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["spice_cases"],r["spice_passes"]),(450,72,72))
        self.assertEqual((r["nonpositive_tail_condition_count"],r["prior_rail_refusal_count"]),(117,6))
        for q in r["rows"]:
            w=reference(q["forced_emitter_v"],q["prior_control_output_v"])
            self.assertEqual(q["forward_tail_current_condition"],w>0)
            if "spice_current_a"in q:self.assertLessEqual(abs(q["spice_current_a"]-w),r["limit_a"])
        self.assertFalse(r["actual_emitter_voltage_and_transistor_operating_point_qualified"])
