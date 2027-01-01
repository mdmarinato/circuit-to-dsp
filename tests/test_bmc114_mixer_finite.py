"""Finite-gain algebra can explain numeric refusals but not overload."""
import json
from unittest import TestCase
from scripts.check_bmc114_mixer_finite import ROOT,finite
class BMC114MixerFiniteTests(TestCase):
    def test_finite_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc114-mixer-finite-1049.json").read_text())
        p=json.loads((ROOT/"database/source-revision-audits/bmc114-mixer-dc-1048.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["prior_ideal_refusals"],r["nominal_rail_refusals"]),(40,40,2,10))
        for q,old in zip(r["rows"],p["rows"]):
            w=finite(q["electrical_fractions_from_pin1"],q["imposed_band_v"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual_v"])),r["limit_v"])
            self.assertEqual(q["prior_ideal_pass"],old["numeric_pass"])
            self.assertEqual(q["within_nominal_12v_rails"],old["within_nominal_12v_rails"])
        self.assertFalse(r["actual_TL074_and_whole_circuit_qualified"])
