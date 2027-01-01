"""Forced gate output retains above-nominal cases."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc101_gate_output import ROOT

class BMC101GateOutputTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-gate-output-896.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e75ad4d087e5046b4fc8cb6f2c810640902ef401c7df12a251f703f7fc1d896a")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["above_5v_output_count"]),(36,36,6))
        self.assertTrue(all(q["actual_gate_v_gate_a_led_a"]==[0.,0.,0.] for q in r["rows"]if q["forced_comparator_output_v"]<=0))
        self.assertFalse(r["actual_comparator_output_swing_diode_or_LED_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
