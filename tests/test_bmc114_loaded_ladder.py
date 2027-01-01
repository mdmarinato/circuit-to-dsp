"""Compare independent active-set solution and preserve loaded-ladder refusals."""
import json
from unittest import TestCase
from scripts.check_bmc114_loaded_ladder import ROOT,reference
class BMC114LoadedLadderTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc114-loaded-ladder-1050.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["unordered_loaded_ladders"]),(44,44,40))
        for q in r["rows"]:
            w,i=reference(q["forced_break_v"],q["imposed_input_v"],q["generic_forward_v"],q["generic_series_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual_v"])),r["limit_v"])
            self.assertTrue(all(x>=0 for x in i))
            self.assertEqual(q["loaded_ladder_ordered"],q["forced_break_v"]>=w[0]>=w[1]>=0>=w[2]>=w[3]>=-q["forced_break_v"])
        self.assertFalse(r["actual_1N60P_diode_law_and_TL074_drives_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_loaded_nodes_not_fixed_thresholds(self):
        v,_=reference(1.,6.,.2,20.)
        self.assertGreater(v[0],1.)
        self.assertGreater(v[3],0.)
