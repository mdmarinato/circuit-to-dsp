"""Independent static authored pair, not an inferred manufacturer device."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc109_generic_pair_dc import ROOT,reference
class BMC109GenericPairDCTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc109-generic-pair-dc-1013.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"06baee3550a83a98ab850a3b0cba8592d249f098962d006d1408c77b7f52eca9")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["forward_base_collector_cases"]),(72,72,0))
        for q in r["rows"]:
            w=reference(q["rail_v"],q["imposed_control_v"],q["trim_fraction"],q["input_v"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(q["actual_v"],w)),r["limit_v"])
        self.assertFalse(r["actual_2N3904_and_calibrated_control_qualified"])
