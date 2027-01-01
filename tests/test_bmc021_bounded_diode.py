"""Manufacturer typical family source domain and explicit refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc021_bounded_diode import ROOT,candidate

class BMC021BoundedDiodeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc021-bounded-diode-848.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"0427af2345e454bf010bbb56bf49dca57b5a3de87ae4f6d999e3cb71ada9e575")
        r=json.loads(raw)
        self.assertEqual((r["tested"],r["passes"],r["zero_refusals"],r["no_unique_segment_refusals"]),(10,10,1,6))
        self.assertTrue(r["opposite_diode_forced_open"])
        self.assertFalse(r["actual_fitted_manufacturer_or_dynamic_switching_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(candidate(0.,[])["status"],"refused_zero_branch")
        for row in r["rows"]:
            if "numeric_pass"in row:self.assertTrue(row["within_graph_segment"])
