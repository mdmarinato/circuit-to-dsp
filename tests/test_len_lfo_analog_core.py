"""Actual isolated closed-loop core retains natural-startup refusals."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_lfo_analog_core import ROOT,RAILS,FRACTIONS,CAPS,STARTUP,SPREAD_LIMIT


class LenLfoAnalogCoreTests(TestCase):
    def test_exact_observed_population_and_preserved_slow_startup_failures(self):
        raw=(ROOT/"database/source-revision-audits/len-lfo-analog-core-449.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "3031d18ee6a0dc1694851fbd8b2a03078429e06ce3378e527c977dbc1d7045eb")
        r=json.loads(raw)
        self.assertEqual(len(r["rows"]),len(RAILS)*len(FRACTIONS)*len(CAPS)*len(STARTUP))
        self.assertTrue(all(v["observed"] for v in r["rows"]))
        self.assertEqual(sum(v["periodic_trace_observed"] for v in r["rows"]),18)
        refused=[v for v in r["rows"] if not v["periodic_trace_observed"]]
        self.assertEqual(len(refused),6)
        self.assertTrue(all(v["startup"]=="natural_dc_op" and v["capacitor_f"]==CAPS[1] for v in refused))
        for v in r["rows"]:
            if v["periodic_trace_observed"]:
                self.assertLessEqual(v["relative_period_spread"],SPREAD_LIMIT)
        self.assertFalse(r["original_bidirectional_sine_shaper_loading_included"])
        self.assertFalse(r["actual_device_startup_qualified"])
        self.assertFalse(r["oscillation_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
