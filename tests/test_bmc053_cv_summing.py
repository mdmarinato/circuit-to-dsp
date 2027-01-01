"""Scope and receipt checks for imposed CV summing nodes."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc053_cv_summing import ROOT,FRACTIONS,MODS,OFFSET_CASES,RAILS
class BMC053CVSumTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc053-cv-summing-933.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"4065e25c4f1abe921a3232525b260f04f2deb796058f8ec767ee6323440f5b4e")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(54,54))
        self.assertEqual(len({(tuple(q["electrical_fractions"]),q["forced_mod_v"],q["forced_offset_v"],q["forced_rail_v"]) for q in r["rows"]}),len(FRACTIONS)*len(MODS)*len(OFFSET_CASES)*len(RAILS))
        self.assertTrue(all(q["max_error_v_or_a"]<=r["limit_v_or_a"]for q in r["rows"]))
        self.assertTrue(r["normal_offset_5V_is_forced_not_regulator_proof"])
        self.assertFalse(r["actual_PNP_diode_OTA_current_transfer_or_calibration_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
