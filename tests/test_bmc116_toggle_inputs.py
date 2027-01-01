"""Toggle conditioning stays independent of unknown firmware pull-up states."""
import json
from unittest import TestCase
from scripts.check_bmc116_toggle_inputs import ROOT,ref
class BMC116ToggleInputTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc116-toggle-inputs-1087.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["candidate_threshold_matches"],r["nominal_supply_boundary_refusals"]),(72,72,72,24))
        for q in r["rows"]:
            w=[ref(q["forced_vdd_v"],s,q["imposed_closed_resistance_ohm"],l)for s,l in zip(q["closed_toggles_RT_MT"],q["forced_pin_sink_a"])]
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual_v"])),r["limit_v"])
        self.assertFalse(r["actual_pullup_register_switch_bounce_and_firmware_modes_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
