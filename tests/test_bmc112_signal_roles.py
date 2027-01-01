"""Shared bank and sliding three-bit windows with incomplete header mapping."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc112_signal_roles import ROOT,CHANNEL_PINS
class BMC112SignalRolesTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc112-signal-roles-1032.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"4a6874d419a6f30da4e64b20ff81d43148c8eab7533d94037208f13bf05b4de5")
        r=json.loads(raw)
        self.assertEqual(r["header_label_count"],16)
        self.assertEqual(r["header_numbers_not_shown"],[9,11])
        self.assertTrue(r["counter_Q7_drawn_unconnected"])
        for j,div in enumerate((1,2,4,8)):
            q=r["mux_visible_signal_pins"][str(div)]
            self.assertEqual([q[str(x)]for x in CHANNEL_PINS],[f"step{i+1}"for i in range(8)])
            self.assertEqual([q[x]for x in ("11","10","9")],[f"Q{j+1}",f"Q{j+2}",f"Q{j+3}"])
        self.assertFalse(r["actual_physical_header_order_and_power_assignment_qualified"])
