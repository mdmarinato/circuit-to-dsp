"""Joined conditional signal path keeps three independent refusal dimensions."""
import json
from unittest import TestCase
from scripts.check_bmc114_joined_dc import ROOT,reference
class BMC114JoinedDCTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc114-joined-dc-1053.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(60,60))
        self.assertEqual((r["unordered_ladder_count"],r["mixer_rail_refusals"],r["output_boundary_refusals"]),(48,8,18))
        for q in r["rows"]:
            br=q["forced_break_v"]
            w=reference(br,q["imposed_input_v"],q["electrical_fractions_from_pin1"],q["imposed_load_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual_v"])),r["limit_v"])
            self.assertEqual(q["ordered_loaded_ladder"],br>=w[0]>=w[1]>=0>=w[2]>=w[3]>=-br)
            self.assertEqual(q["mixer_inside_nominal_12v_rails"],abs(w[11])<12)
            self.assertEqual(q["output_inside_nominal_5p1v"],abs(w[-1])<=5.1)
        self.assertFalse(r["actual_diode_models_opamps_and_full_source_graph_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
