"""Manufacturer candidate test numbers are not extrapolated to actual 12 V."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc112_mux_loaded_buffer import ROOT,reference
class BMC112MuxBufferTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc112-mux-loaded-buffer-1040.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7d74fba1fb3f8c8500b2d323034180f1b9a37a94dcb690f471ead23319593cd0")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(72,72))
        self.assertEqual(r["candidate_test_conditions"],[[10,180,400],[15,125,240]])
        for q in r["rows"]:
            w=reference(q["forced_wiper_v"],q["imposed_fixed_switch_ohm"],q["imposed_buffer_input_ohm"],q["load_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(q["actual_v"],w)),r["limit_v"])
        self.assertFalse(r["actual_12V_switch_resistance_and_buffer_input_load_qualified"])
