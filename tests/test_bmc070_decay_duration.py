"""Do not invent gate duration when a fixed threshold cannot be crossed."""
import json
from unittest import TestCase
from scripts.check_bmc070_decay_duration import ROOT,status
class BMC070DecayDurationTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc070-decay-duration-1124.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["finite_cases"],r["nonpositive_cases"],r["initial_not_above_cases"]),(270,270,168,24,78))
        self.assertEqual(r["outside_author_range_finite_cases"],0)
        for q in r["traces"]:self.assertLessEqual(q["max_error_v"],r["limit_v"])
        for q in r["rows"]:
            kind,cross=status(q["ideal_length_threshold_v"],q["initial_cap_v"])
            self.assertEqual((kind,cross),(q["duration_class"],q["ideal_crossing_s"]))
            if q["sample_quantization_error_s"] is not None:self.assertLessEqual(abs(q["sample_quantization_error_s"]),1/r["rate_hz"])
        self.assertFalse(r["actual_initial_charge_comparator_offset_pot_taper_and_gate_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
