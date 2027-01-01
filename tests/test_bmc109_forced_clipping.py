"""Forced branch comparisons preserve exact transition and nominal level ambiguity."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc109_forced_clipping import ROOT,reference,deck
class BMC109ForcedClippingTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc109-forced-clipping-1008.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"85a9cac0c6bf2f0d16cbf79e6d8c21f0d03a1cdd132eabb4c02dc51981c9d5be")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["above_nominal_5v_count"],r["exact_transition_state_refusals"]),(54,54,30,6))
        for q in r["rows"]:
            w=reference(q["imposed_drive_v"],q["imposed_LED_drop_v"],q["load_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(q["actual"],w)),r["limit_v_or_a"])
        for d in (1.6,2,2.2):
            for sign in (-1,1):
                with self.assertRaises(ValueError):deck(sign*d*11/10,d,10000)
        self.assertFalse(r["actual_LED_iv_and_physical_swing_qualified"])
