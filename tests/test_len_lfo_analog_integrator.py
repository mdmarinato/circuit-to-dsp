"""Actual finite translated integrator isolated slope diagnostic only."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_lfo_analog_integrator import ROOT,CAPS,RAILS,RATE_V,REL_LIMIT,INPUT_LIMIT,TL074_SHA


class LenLfoAnalogIntegratorTests(TestCase):
    def test_exact_actual_isolated_integrator_population(self):
        raw=(ROOT/"database/source-revision-audits/len-lfo-analog-integrator-447.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "2aae110f61f4395a58339c9ec47565c73aace33ce551ba42730f2646644a5d0b")
        r=json.loads(raw)
        self.assertEqual(r["selected_model_sha256"],TL074_SHA)
        self.assertEqual(len(r["rows"]),len(CAPS)*len(RAILS)*len(RATE_V))
        for v in r["rows"]:
            self.assertTrue(v["observed"])
            self.assertTrue(v["pass"])
            self.assertLessEqual(v["relative_slope_error"],REL_LIMIT)
            self.assertLessEqual(v["forced_input_max_error_v"],INPUT_LIMIT)
        self.assertTrue(r["negative_control"]["refused"])
        self.assertFalse(r["oscillation_qualified"])
        self.assertFalse(r["actual_oscillator_startup_qualified"])
        self.assertFalse(r["original_vendor_model_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
