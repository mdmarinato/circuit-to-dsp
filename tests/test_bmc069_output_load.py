"""Reconcile forced voltage/current observations and retain real-device boundary."""
import json
from unittest import TestCase
from scripts.check_bmc069_output_load import ROOT,ref
class BMC069OutputLoadTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc069-output-load-1112.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["above_nominal_5v"]),(144,144,8))
        for q in r["rows"]:
            w=ref(q["forced_comparator_v"],q["imposed_signal_drop_v"],q["imposed_LED_drop_v"],q["imposed_load_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual"])),r["limit"])
            self.assertEqual(q["actual"][0]>5,q["above_nominal_5v"])
        self.assertFalse(r["actual_diode_IV_TL074_swing_loaded_current_LED_light_AND_pulse_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
