"""Numerical agreement must not conceal the candidate supply-current refusal."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc050_gate_trigger_loads import ROOT,RON,LEDS,LOADS,SELECT
class BMC050GateTriggerTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc050-gate-trigger-loads-947.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5c37b43b542b6be4bb045c821681dc4d44160ef7213f8438f085b84149a69de5")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(36,36))
        self.assertEqual(len({(q["imposed_constant_switch_ohm"],tuple(q["hypothetical_LED_drops_v"]),tuple(q["output_loads_ohm"]),q["selector"])for q in r["rows"]}),len(RON)*len(LEDS)*len(LOADS)*len(SELECT))
        self.assertEqual((r["candidate_avoid_supply_current_condition_met"],r["candidate_avoid_supply_current_condition_refused"]),(0,36))
        self.assertTrue(all(q["candidate_pin4_to_pin3_switch_drop_v"]>.8 for q in r["rows"]))
        self.assertFalse(r["actual_LED_and_CD4066_supply_current_and_control_behavior_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
