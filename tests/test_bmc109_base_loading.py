"""Input loading must not be conflated with a fitted transistor."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc109_base_loading import ROOT,reference
class BMC109BaseLoadingTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc109-base-loading-1009.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5eb7ad5aa6d1f0fc1ae5a575e1f3dceae205a1c059808e3e6b83f44dbfc4eb23")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(75,75))
        self.assertGreater(max(abs(q["shift_from_unloaded_v"])for q in r["rows"]),.009)
        for q in r["rows"]:
            self.assertLessEqual(abs(q["actual_base_v"]-reference(q["source_v"],q["source_series_ohm"],q["imposed_base_current_a"])),r["limit_v"])
        self.assertFalse(r["actual_transistor_base_current_qualified"])
