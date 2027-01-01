"""Candidate CMOS pin roles and settled truth table, not timing guarantee."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc112_cmos_candidates import ROOT,HASHES
class BMC112CMOSCandidateTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc112-cmos-candidates-1033.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5a0f3f758f026fc6540615c36f77e158650ee8063c1817399691a6dba93e7152")
        r=json.loads(raw)
        self.assertEqual(r["manufacturer_sha256"],HASHES)
        self.assertEqual((len(r["rows"]),r["matches"]),(61,61))
        self.assertTrue(r["counter_negative_edge"]and r["reset_high_clears_all_bits"])
        for c,b,a,k in r["mux_truth_table_CBA"]:self.assertEqual(4*c+2*b+a,k)
        self.assertFalse(r["actual_fitted_orderables_and_ripple_timing_qualified"])
