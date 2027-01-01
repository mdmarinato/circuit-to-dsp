"""Literal joined arithmetic node and conditional half-magnitude recombiner."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc113_joined_arithmetic import ROOT,reference,deck
class BMC113JoinedArithmeticTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc113-joined-arithmetic-1027.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"67a61e266913f860aecc6347d7ae9d95653a9fcce63d9999fde4a679e45b0565")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(36,36))
        for q in r["rows"]:
            w=reference(q["a_v"],q["b_v"],q["imposed_drop_v"],q["load_ohm"])
            self.assertLessEqual(max(abs(x-y)for x,y in zip(q["actual"],w)),r["limit_v_or_a"])
            self.assertLess(q["literal_abs_error_v"],q["prose_abs_error_v"])
        with self.assertRaises(ValueError):deck(1,1,.5,10000)
        self.assertTrue(r["prior_8_rail_and_6_exact_transition_refusals_retained"])
        self.assertFalse(r["actual_diode_and_device_load_qualified"])
