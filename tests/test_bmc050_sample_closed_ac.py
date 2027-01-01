"""Conditional closed path: both tap hypotheses and candidate RON corners."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc050_sample_closed_ac import ROOT,TAPS,RON,SLEW,LOADS,FREQS
class BMC050ClosedACTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc050-sample-closed-ac-944.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"fa3e88b9adbf4d32b6f4c4b0de8daa54e6c9b0f9d4783736701bc5154bb310ee")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(486,486))
        self.assertEqual(len({(q["tap_hypothesis"],q["imposed_constant_switch_ohm"],q["slew_track_ohm"],tuple(q["output_loads_ohm"]),q["frequency_hz"])for q in r["rows"]}),len(TAPS)*len(RON)*len(SLEW)*len(LOADS)*len(FREQS))
        self.assertIsNone(r["actual_sample_tap"])
        self.assertTrue(r["actual_Ron_is_voltage_temperature_dependent_and_unqualified"])
        self.assertFalse(r["actual_TL072_switch_and_calibration_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
