"""Conditional collector model and one candidate logic table, not all populations."""
import json
from unittest import TestCase
from scripts.check_bmc072_open_collector import ROOT,ref
class BMC072OpenCollectorTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc072-open-collector-1147.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["nominal_5v_candidate_state_cases"],r["table_state_unknown_cases"],r["above_vdd_cases"]),(63,63,21,42,6))
        for q in r["rows"]:
            w=ref(q["forced_vdd_v"],q["collector_mode"],q["imposed_collector_A_or_V"],q["imposed_receiver_a"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual"])),r["limit"])
            if q["forced_vdd_v"]!=5:self.assertIsNone(q["candidate_4001B_5v_state"])
        self.assertFalse(r["actual_LM339_saturation_leakage_other_logic_populations_and_protection_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
