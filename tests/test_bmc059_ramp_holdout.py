"""Source photo shape check detects adjacent-center mutation even with five levels."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc059_ramp_holdout import ROOT
class BMC059RampHoldoutTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc059-ramp-holdout-969.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"65d6f59d384fe88a803cc45207a720553923fab1f6482dd0e72946ba604b2daa")
        r=json.loads(raw)
        self.assertEqual((r["passes"],r["scalar_comparisons_per_host"]),(2,12288))
        for q in r["rows"]:
            for m in q["js_metrics"]+q["native_metrics"]:
                self.assertEqual(m["step_counts"],[3,5,8])
                self.assertEqual(m["5MX_interior_intervals_samples"],[256,256,256])
        self.assertTrue(r["mutant_retains_five_levels"])
        self.assertTrue(r["mutant_uniform_spacing_refused"])
        self.assertFalse(r["source_photo_calibrated_voltage_timing_qualified"])
        self.assertFalse(r["actual_comparator_transfer_and_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
