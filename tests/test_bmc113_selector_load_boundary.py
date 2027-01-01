"""Zero-current boundary is not a confirmed physical minimum load."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc113_selector_load_boundary import ROOT
class BMC113SelectorLoadBoundaryTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc113-selector-load-boundary-1025.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6c8d4063b4ea777d20064e69421030029b110d3d01cb91711352949cec6c37df")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["numeric_passes"],r["side_passes"],r["below_boundary_refusals"]),(24,24,24,12))
        for q in r["rows"]:
            self.assertEqual(q["forward_current_condition"],q["load_factor"]>1)
        self.assertEqual(r["previous_reverse_current_refusals_retained"],12)
        self.assertFalse(r["actual_load_qualification_and_switching_qualified"])
