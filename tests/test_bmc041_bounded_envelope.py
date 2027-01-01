"""Exercise exact attainable extrema, refusal and independent oracle."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc041_bounded_envelope import ROOT,measure

class BMC041EnvelopeTests(TestCase):
    def test_certificate(self):
        raw=(ROOT/"database/source-revision-audits/bmc041-bounded-envelope-792.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"88204c793b39e6a0646db015d5d54ddb2e47574c21023f8895f608338f10c571")
        r=json.loads(raw);re=measure()
        self.assertEqual((r["boxes_inside_ideal_rails"],len(r["rows"]),r["grid_points_total"]),(16,20,500))
        for a,b in zip(r["rows"],re["rows"]):
            self.assertEqual(a["output_coefficients"],b["output_coefficients"])
            self.assertEqual(a["internal_max_abs_v"],b["internal_max_abs_v"])
            self.assertEqual(a["strictly_inside_ideal_rails_for_entire_box"],b["strictly_inside_ideal_rails_for_entire_box"])
            self.assertLess(b["max_grid_oracle_error_v"],1e-12)
            self.assertEqual(a["strictly_inside_ideal_rails_for_entire_box"],a["electrical_fractions"]!=[1,1])
        self.assertEqual((r["prior_rail_refusals_retained"],r["prior_numeric_refusals_retained"]),(22,1))
        self.assertFalse(r["actual_headroom_qualified"])
