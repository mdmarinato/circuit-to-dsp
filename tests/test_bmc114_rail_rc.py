"""Three visible bypass capacitors per rail, with conditional loads."""
import json
from unittest import TestCase
from scripts.check_bmc114_rail_rc import ROOT,reference,CAP
class BMC114RailRCTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc114-rail-rc-1058.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(108,108))
        self.assertEqual(r["drawn_bypass_f_per_rail"],[1e-8]*3)
        self.assertAlmostEqual(CAP,10.03e-6)
        for q in r["rows"]:
            want=reference(q["frequency_hz"],q["imposed_load_ohm"])
            self.assertLessEqual(abs(complex(*q["actual"])-want),r["limit_v_per_v"])
            self.assertLessEqual(q["other_rail_abs"],r["limit_v_per_v"])
        self.assertFalse(r["actual_ground_coupling_dynamic_device_load_and_ESR_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
