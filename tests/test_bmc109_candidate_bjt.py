"""Candidate pin roles cannot qualify omitted fitted transistors or gain extrapolation."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc109_candidate_bjt import ROOT,SHA
class BMC109CandidateBJTTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc109-candidate-bjt-1012.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d42e7ef8de2bd05733eb083777fc08f3708a9b8491e5b02d3d64b8aee4466f78")
        r=json.loads(raw)
        self.assertEqual(r["candidate_pdf_sha256"],SHA)
        self.assertEqual(len(r["candidate_numbered_roles_only"]),4)
        self.assertIsNone(r["BOM_transistor_population"])
        self.assertEqual((r["positive_tail_and_rail_admitted"],r["total_tail_below_lowest_documented_collector_current_test_count"]),(327,81))
        self.assertFalse(r["actual_fitted_manufacturer_gain_or_package_pinout_qualified"])
