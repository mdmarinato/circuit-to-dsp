"""Settled counter sequence, full wrap, reset and pair coverage."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc112_settled_counter import ROOT,measure
class BMC112SettledCounterTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc112-settled-counter-1034.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"97be189837a025223339e27516fa597e974ee89c42e259ee5a292827fd2156c1")
        r=json.loads(raw)
        self.assertEqual(json.loads(json.dumps(measure())),r)
        self.assertEqual((r["address_scalar_comparisons"],r["wrap_count"],r["ordered_div1_div8_pairs_first64"],r["equal_address_count_first64"]),(1268,0,64,8))
        self.assertTrue(r["all_addresses_match"])
        self.assertFalse(r["actual_clock_reset_ripple_and_switch_timing_qualified"])
