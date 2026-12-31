"""Conditional actual waveform-code replay and independently timed analog response."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_digilfo_dac_to_output import ROOT,ideal,N,SAMPLE_DELAY
import numpy as np

class LenDigiLFODACToOutputTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-digilfo-dac-to-output-577.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"3490dec22119a08c66890741b1a731b4db4d0ef60359638db2bb3a72b947e56c")
        r=json.loads(raw);self.assertEqual(r["total_sample_lane_comparisons"],1440)
        self.assertTrue(all(x["passes"]for x in r["rows"]))
        self.assertLess(max(max(x["output_lane_max_error_V"])for x in r["rows"]),.0072)
        self.assertGreater(min(x["swapped_lane_error_V"]for x in r["rows"]),4.6)
        self.assertGreater(max(x["uniform_vs_actual_latch_reference_max_difference_V"]for x in r["rows"]),.008)
        self.assertFalse(r["actual_physical_latch_timing_qualified"]);self.assertFalse(r["actual_DAC_voltage_settling_qualified"])
    def test_independent_zoh_initial_condition(self):
        v=np.asarray([[0.,2.048,4.095],[1.,2.048,4.095]])
        y=ideal(np.asarray([0.,50e-6]),v)
        self.assertAlmostEqual(y[0,0],-5*100/101)
        self.assertGreater(y[1,0],y[0,0]);self.assertAlmostEqual(y[1,1],y[0,1])
