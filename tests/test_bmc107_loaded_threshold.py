"""Retain grounded-normal CV loading rather than simplify it to zero."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc107_loaded_threshold import ROOT,reference
class BMC107LoadedThresholdTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc107-loaded-threshold-991.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6ccc179adf57e841888a6a8b75340c80c458a93f28db1d8eeba9a210cfd4dae3")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(180,180))
        for q in r["rows"]:
            w=reference(q["rail_v"],q["threshold_feed_ohm"],q["threshold_fraction"],q["cv_fraction"],q["imposed_cv_v"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(q["actual_v"],w)),r["limit_v"])
        self.assertAlmostEqual(r["grounded_CV_knob_threshold_span_at_positive_endpoint_v"],2/3)
        self.assertFalse(r["actual_comparator_input_bias_taper_and_ground_normal_qualified"])
