"""Candidate nominal test domain is not a clipping-voltage model."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc101_zener_domain import ROOT,DATASHEET_SHA,CANDIDATES

class BMC101ZenerDomainTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-zener-domain-897.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"a0da61e4fda64ed7d118f56d7ed0614648f9efa202d85fa305390f711de17702")
        r=json.loads(raw)
        self.assertEqual(r["manufacturer_pdf_sha256"],DATASHEET_SHA)
        self.assertEqual(r["manufacturer_candidates"],CANDIDATES)
        self.assertEqual((len(r["rows"]),r["passes"]),(10,10))
        self.assertTrue(r["conditional_budget_below_nominal_test_current"])
        self.assertFalse(r["actual_fitted_part_or_low_current_reverse_curve_qualified"])
        self.assertFalse(r["clipping_voltage_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
