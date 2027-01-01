"""Keep internal and external threshold meanings and rail excursions separate."""
import json
from unittest import TestCase
from scripts.check_bmc072_input_boundary import ROOT,reference,classify
class BMC072InputBoundaryTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc072-input-boundary-1145.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["internal_threshold_disagreements"],r["external_vs_drawn_disagreements"],r["above_supply_cases"]),(216,216,10,62,20))
        for q in r["rows"]:
            w=reference(q["forced_rail_v"],q["external_input_v"],q["imposed_diode_drop_v"],q["source_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual_v"])),r["limit_v"])
            self.assertEqual(classify(*q["actual_v"]),q["drawn_internal_threshold"])
        self.assertFalse(r["actual_diode_IV_LM339_common_mode_threshold_and_input_protection_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
