"""Do not infer mechanical tracking from independent candidate tolerance corners."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_taper_corners import ROOT,PRIOR,PRIOR_SHA

class BMC054TaperCornersTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-taper-corners-926.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5bdb4adea5737c86e729a7d177dce526f48354d5f86080d7dc0f6623d612f08a")
        r=json.loads(raw)
        self.assertEqual(sha256(PRIOR.read_bytes()).hexdigest(),PRIOR_SHA)
        self.assertEqual((len(r["level_rows"]),r["level_passes"],len(r["pan_rows"]),r["pan_passes"]),(18,18,81,81))
        self.assertLess(r["level_wiper_range"][0],.55)
        self.assertGreater(r["pan_sum_range"][1],1.)
        self.assertFalse(r["joint_mechanical_tracking_distribution_qualified"])
        self.assertFalse(r["actual_part_taper_and_board_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
