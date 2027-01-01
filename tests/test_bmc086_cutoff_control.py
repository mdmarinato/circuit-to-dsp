"""Retain each documented FREQ variant and only one visible external CV input."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc086_cutoff_control import ROOT,PRIOR,CONFIGS,FRACTIONS,CV,reference


class BMC086CutoffControlTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc086-cutoff-control-774.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"20ddf3bbc35ea7ca0ec6b1ed5cff44f6fb23cf47c9c49c48ec55088f76327841")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],PRIOR)
        self.assertEqual(len(r["rows"]),len(CONFIGS)*len(FRACTIONS)*len(CV))
        self.assertEqual(r["passes"],72)
        for row in r["rows"]:
            want=reference(row["rail_v"],row["freq_wiper_resistor_ohm"],row["electrical_fractions"],row["visible_cv_v"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(row["actual"],want)),r["limit_v"])
        self.assertAlmostEqual(r["nominal_12v_max_freq_only_lower_v"],-2.64,places=6)
        self.assertAlmostEqual(r["15v_resistor_variants_max_freq_only_lower_v"]["120000"],-2.75,places=6)
        self.assertAlmostEqual(r["15v_resistor_variants_max_freq_only_lower_v"]["150000"],-2.2,places=6)
        self.assertTrue(r["second_CV_input_not_invented"])
        self.assertTrue(r["BOM_15v_untested"])
        self.assertFalse(r["actual_diode_control_loading_and_pot_taper_qualified"])
