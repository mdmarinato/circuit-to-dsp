"""All three threshold ordering cases and distinct loaded electrical controls."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc059_threshold_controls import ROOT,FRACTIONS,CVS,RAILS
class BMC059ThresholdTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc059-threshold-controls-951.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ad4137322dd2871112cd3102dc925f4633925421fd9e299b3db39ea24799ef8a")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(40,40))
        self.assertEqual(len({(tuple(q["electrical_fractions_from_ground_end"]),tuple(q["forced_cv_v"]),q["forced_filtered_rail_v"])for q in r["rows"]}),len(FRACTIONS)*len(CVS)*len(RAILS))
        self.assertEqual({q["threshold_order"]for q in r["rows"]},{"top_greater","bottom_greater","equal"})
        self.assertFalse(r["actual_TL074_comparator_inputs_and_body_package_qualified"])
        self.assertFalse(r["actual_mechanical_pot_tracking_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
