"""Nominal and absolute stress boundaries are separate, not actual chip damage."""
import json
from unittest import TestCase
from scripts.check_bmc116_adc_clamps import ROOT,ref
class BMC116ADCClampTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc116-adc-clamps-1085.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["nominal_range_refusals"],r["absolute_voltage_boundary_refusals"]),(54,54,40,24))
        for q in r["rows"]:
            w=ref(q["imposed_raw_v"],q["generic_forward_v"],q["generic_slope_ohm"],q["forced_pin_sink_a"])
            self.assertLessEqual(abs(w-q["actual_adc_v"]),r["limit_v"])
            self.assertEqual(q["inside_candidate_abs_max_voltage"],-.3<=w<=5.3)
        self.assertFalse(r["actual_fitted_schottky_pic_internal_protection_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
