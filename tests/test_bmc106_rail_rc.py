"""Visible supply RC with imposed resistive loads and separate rails."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc106_rail_rc import ROOT,reference
class BMC106RailRCTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc106-rail-rc-987.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6f14d736d8feaa39724e5e46973260cedab4d8ba0bbfba49cf6f17a919459cd1")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(108,108))
        self.assertEqual(r["drawn_bypass_f_per_rail"],[1e-8,1e-8])
        for q in r["rows"]:
            self.assertLessEqual(abs(complex(*q["actual"])-reference(q["frequency_hz"],q["imposed_load_ohm"])),r["limit_v_per_v"])
            self.assertLessEqual(q["other_rail_abs"],r["limit_v_per_v"])
        self.assertFalse(r["actual_ground_coupling_dynamic_device_load_and_ESR_qualified"])
        self.assertFalse(r["physical_connector_pinout_qualified"])
