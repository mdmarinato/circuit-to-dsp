"""Loaded break control and signed ladder boundaries, including inversion."""
import json
from unittest import TestCase
from scripts.check_bmc114_break_control import ROOT,ref
class BMC114BreakControlTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc114-break-control-1047.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(72,72))
        self.assertEqual((r["reversed_break_count"],r["zero_break_count"],r["rail_boundary_count"]),(10,10,0))
        for row in r["rows"]:
            want=ref(row["forced_rails_v"],row["break_electrical_fraction"],row["forced_cv_v"],row["cv_electrical_fraction"])
            self.assertLessEqual(max(abs(x-y)for x,y in zip(want,row["actual_v"])),r["limit_v"])
            self.assertEqual(row["ordered_positive_break"],want[1]>0)
        self.assertAlmostEqual(ref(12.,1.,0.,0.)[1],6.)
        self.assertAlmostEqual(ref(15.,1.,0.,0.)[1],50/9)
        self.assertFalse(r["actual_diode_threshold_loading_and_TL074_headroom_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
