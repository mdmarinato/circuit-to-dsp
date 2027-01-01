"""Retain numerical refusals and original trim range independently."""
import json
from unittest import TestCase
from scripts.check_bmc077_calibration import ROOT,plan,ref
class BMC077CalibrationTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc077-calibration-1157.json").read_text())
        self.assertEqual((len(r["rows"]),r["numeric_passes"],r["feasible_target_cases"],r["refused_target_cases"]),(24,74,18,6))
        for q in r["rows"]:
            p=plan(q["forced_buffer_high_v"],q["imposed_output_load_ohm"],q["target_LSB_v"])
            self.assertEqual(p,(q["required_trim_ohm"],q["bounded_trim_ohm"],q["target_feasible_within_original_trim"]))
            for o in q["observations"]:
                w=ref(o["code"],q["forced_buffer_high_v"],q["imposed_output_load_ohm"],p[1])
                self.assertAlmostEqual(w,o["expected_v"])
                self.assertEqual(abs(o["actual_v"]-w)<=r["limit_v"],o["numeric_pass"])
        self.assertFalse(r["actual_TL072_headroom_pot_tolerance_calibration_supply_and_physical_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
