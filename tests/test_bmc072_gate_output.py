"""Original terminal and LED loading do not prove a driven 5 V output."""
import json
from unittest import TestCase
from scripts.check_bmc072_gate_output import ROOT,ref
class BMC072GateOutputTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc072-gate-output-1148.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["forced_5v_terminal_below_4_95_cases"],r["candidate_4001_current_demand_above_table_minimum_cases"]),(40,40,4,8))
        for q in r["rows"]:
            w=ref(q["forced_Q_v"],q["imposed_LED_drop_v"],q["imposed_terminal_load_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual"])),r["limit"])
        self.assertFalse(r["actual_six_gate_population_drive_and_LED_IV_fanout_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
