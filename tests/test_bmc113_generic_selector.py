"""Static generic selector retains missing ngspice DC points and prior refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc113_generic_selector import ROOT,reference
class BMC113GenericSelectorTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc113-generic-selector-1029.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f4e62f7aa03e4425b2cefb42911d8e5ca7b76f9d9bdfa24c199f2173e4e8e2dc")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["missing_exact_DC_points"],r["exact_tie_cases"]),(66,60,6,30))
        for q in r["rows"]:
            if q["status"]=="measured":
                w=reference(*q["input_v"],q["selector"],q["load_ohm"])
                self.assertLessEqual(max(abs(a-b)for a,b in zip(q["actual_v"],w)),r["limit_v"])
            else:self.assertIsNone(q["actual_v"])
        self.assertEqual(r["prior_selector_branch_refusals_retained"],12)
        self.assertFalse(r["actual_TL074_1N4148_saturation_recovery_and_load_qualified"])
