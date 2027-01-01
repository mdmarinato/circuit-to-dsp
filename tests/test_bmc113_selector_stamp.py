"""Alternate numerical stamp may recover points without erasing original refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc113_selector_stamp import ROOT
class BMC113SelectorStampTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc113-selector-stamp-1030.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5181199e8af0146b7bc0e17820aa526fe2dbda1e96e379373087ef49ddf73ef2")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["alternate_passes"],r["original_missing_refusals_retained"],r["original_missing_recovered_separately"]),(66,66,6,6))
        self.assertEqual(r["alternate_missing_points"],0)
        self.assertFalse(r["actual_fitted_amp_and_diode_qualified"])
