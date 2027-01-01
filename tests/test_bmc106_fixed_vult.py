"""Compiled receipt, fixed profile refusal and exact-output count."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc106_fixed_vult import ROOT,source
class BMC106FixedVultTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc106-fixed-vult-986.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"a56d07f77cd706dd6e3c2dfb070b02cd685c2de81fb31d61826013a965f2d34a")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["js_passes"],r["native_passes"]),(6,6,6))
        self.assertEqual(r["scalar_comparisons_per_host"],230400)
        self.assertEqual(r["refusal_controls"],2)
        for q in r["rows"]:
            self.assertLessEqual(q["js_error_v"],r["limit_v"])
            self.assertLessEqual(q["native_error_v"],r["limit_v"])
        for p in ((0,0,1),(1,0,1)):
            with self.assertRaises(ValueError):source(p)
        self.assertFalse(r["actual_plugin_and_hardware_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
