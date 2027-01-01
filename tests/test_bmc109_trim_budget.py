"""Finite trim range and unidentifiable zero-current balance must remain explicit."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc109_trim_budget import ROOT,reference,balance
class BMC109TrimBudgetTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc109-trim-budget-1010.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"8af636eaf3881d9bd1335f38e2e8223778bc8debdfb962716f8d1b447406223c")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["no_unique_or_outside_track"]),(70,70,6))
        self.assertIsNone(balance(0,0))
        self.assertGreater(balance(80e-6,120e-6),1)
        for q in r["rows"]:
            w=reference(q["rail_v"],q["forced_collector_a_a"],q["forced_collector_b_a"],q["trim_fraction"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(q["actual_v"],w)),r["limit_v"])
        self.assertFalse(r["actual_transistor_bias_and_square_wave_calibration_qualified"])
