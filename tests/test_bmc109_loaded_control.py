"""Numeric agreement is separate from rail and tail feasibility."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc109_loaded_control import ROOT,reference
class BMC109LoadedControlTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc109-loaded-control-1006.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7e2e6b8b0c0419f0cfd42cca5f909a532faabb3dc09bdb20659763a5a8825dff")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["necessary_rail_refusals"],r["positive_control_outputs"]),(150,150,2,21))
        for q in r["rows"]:
            w=reference(q["rail_v"],q["cv_v"],q["gain_fraction"],q["cv_fraction"])
            self.assertLessEqual(max(abs(x-y)for x,y in zip(q["actual_v"],w)),r["limit_v"])
        self.assertFalse(r["actual_tail_bias_and_TL074_loading_qualified"])
