"""Check open-phase constant-current sensitivity without a leakage specification claim."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc050_open_hold import ROOT,INITIALS,CURRENTS,SLEW
class BMC050OpenHoldTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc050-open-hold-946.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"1cdc8b17cd29cd176242790a16f84b56a7879b14482ff06029376e69f7d3e935")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"]),r["frames_per_case"]),(20,20,4096))
        self.assertEqual(len({(q["initial_storage_v"],q["imposed_signed_current_a"],q["slew_ohm"])for q in r["rows"]}),len(INITIALS)*len(CURRENTS)*len(SLEW))
        self.assertTrue(all(abs(q["storage_drift_v"])<=r["limit_v"]for q in r["rows"]if not q["imposed_signed_current_a"]))
        self.assertTrue(all(q["storage_drift_v"]*q["imposed_signed_current_a"]>0 for q in r["rows"]if q["imposed_signed_current_a"]))
        self.assertTrue(r["diagnostic_currents_are_not_actual_CD4066_5V_leakage_spec"])
        self.assertFalse(r["actual_switch_and_capacitor_leakage_and_charge_injection_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
