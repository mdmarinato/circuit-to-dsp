"""Actual compiled settled count addresses, no CMOS behavior inference."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc112_settled_vult import ROOT,SOURCE
class BMC112SettledVultTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc112-settled-vult-1039.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"4b51059f55dec675aa173fa07aa2ba7ad49a6313f12646ef56ef640c85dc87b0")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],sha256(SOURCE.encode()).hexdigest())
        self.assertEqual(r["scalar_comparisons_per_host"],1268)
        for q in r["rows"]:
            self.assertTrue(q["js_exact"]and q["native_exact"])
            self.assertEqual(q["js_trace_sha256"],q["native_trace_sha256"])
        self.assertFalse(r["actual_cmos_propagation_and_physical_timing_qualified"])
