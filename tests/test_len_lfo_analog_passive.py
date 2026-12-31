"""Exact actual isolated passive LFO reference, not oscillator evidence."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_lfo_analog_passive import ROOT,FRACTIONS,LOADS,FREQS,LIMIT,deck,reference


class LenLfoAnalogPassiveTests(TestCase):
    def test_exact_measured_passive_population(self):
        raw=(ROOT/"database/source-revision-audits/len-lfo-analog-passive-444.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "e8e621e9bc4c5bed0fd8650e06dd99acc42070c2b8d942e06deb6c341fd0faac")
        r=json.loads(raw)
        self.assertEqual(r["observations"],len(FRACTIONS)*len(LOADS)*2*len(FREQS)*3)
        self.assertTrue(all(v["pass"] and v["max_complex_error_v"]<=LIMIT for v in r["rows"]))
        self.assertEqual(len(r["rows"]),20)
        self.assertTrue(all(v["refused"] for v in r["negative_controls"]))
        self.assertFalse(r["actual_pot_curve_qualified"])
        self.assertFalse(r["oscillation_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_exact_nominal_endpoint_and_explicit_loads(self):
        self.assertIn("Vtop fb rate 0",deck(1.,100000,"feedback"))
        self.assertNotIn("Rtop fb rate 0",deck(1.,100000,"feedback"))
        self.assertIn("VdriveRange",deck(.5,100000,"range"))
        self.assertEqual(reference(1.,100000,"feedback",1)[0],1)
        self.assertLess(reference(0.,100000,"feedback",1)[0],.003)
        self.assertLess(reference(.5,10000,"feedback",1)[1],reference(.5,100000,"feedback",1)[1])
