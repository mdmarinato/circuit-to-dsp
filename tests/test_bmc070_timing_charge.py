"""Conditional timing charge current is not real TL074 output capability."""
import json
from unittest import TestCase
from scripts.check_bmc070_timing_charge import ROOT
class BMC070TimingChargeTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc070-timing-charge-1123.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["frames_per_case"]),(12,12,4096))
        self.assertTrue(all(q["max_error_v"]<=r["limit_v"]for q in r["rows"]))
        self.assertEqual(sum(q["sampled_over_10mA_diagnostic_count"]for q in r["rows"]),42)
        self.assertGreater(max(q["sampled_peak_charge_a"]for q in r["rows"]),.29)
        self.assertFalse(r["actual_TL074_output_impedance_current_limit_diode_IV_and_duration_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
