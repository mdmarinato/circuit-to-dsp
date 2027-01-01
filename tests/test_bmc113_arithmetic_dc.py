"""Independent sum/difference numeric match retains necessary rail refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc113_arithmetic_dc import ROOT,reference
class BMC113ArithmeticDCTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc113-arithmetic-dc-1021.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e3caec8073e71e6d44714a3a55bd8bf38ba8727b7d7b90ea0ae582d6aa07239b")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["necessary_12V_rail_refusals"]),(50,50,8))
        for q in r["rows"]:
            w=reference(q["forced_a_v"],q["forced_b_v"],q["load_ohm_each"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(q["actual_v"],w)),r["limit_v"])
        self.assertFalse(r["actual_TL074_input_output_current_and_swing_qualified"])
