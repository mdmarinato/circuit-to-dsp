"""Actual forced threshold and timing-current observations, not oscillator proof."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_lfo_analog_threshold import ROOT,FRACTIONS,LOADS,FEEDBACK,LIMIT,threshold


class LenLfoAnalogThresholdTests(TestCase):
    def test_exact_forced_dc_population_and_control(self):
        raw=(ROOT/"database/source-revision-audits/len-lfo-analog-threshold-446.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "aabeec42366b04e556bc48689c1c81f7d6ecdeaca1f001b762857862abee17a5")
        r=json.loads(raw)
        self.assertEqual(r["observations"],len(FRACTIONS)*len(LOADS)*len(FEEDBACK)*4)
        self.assertEqual(len(r["rows"]),60)
        self.assertTrue(all(v["pass"] and v["max_error"]<=LIMIT for v in r["rows"]))
        for v in r["rows"]:
            self.assertAlmostEqual(v["forced_range_threshold_v"],threshold(v["forced_feedback_v"]))
            self.assertAlmostEqual(v["measured"][2],0.)
            self.assertAlmostEqual(v["measured"][3],v["measured"][0]/300000)
        self.assertTrue(r["negative_control"]["refused"])
        self.assertFalse(r["actual_comparator_qualified"])
        self.assertFalse(r["oscillation_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
