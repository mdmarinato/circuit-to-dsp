"""Original gate divider and author 15 V change, no nominal tolerance invented."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc107_gate_dividers import ROOT,reference
class BMC107GateDividerTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc107-gate-dividers-993.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b49b6fb76b4f4135216a66a0444db8ff5104894dabae208f5f7b7c5c05623052")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(144,144))
        for q in r["rows"]:
            w=reference(q["forced_raw_v"],q["imposed_drop_v"],q["author_series_ohm"],q["load_ohm"])
            self.assertLessEqual(abs(q["actual_v"]-w),r["limit_v"])
        self.assertLess(r["conditional_high_range_v"][0],3)
        self.assertEqual(r["conditional_high_range_v"][1],6)
        self.assertTrue(r["author_nominal_gate_tolerance_not_specified"])
        self.assertFalse(r["actual_gate_level_current_and_LED_qualified"])
