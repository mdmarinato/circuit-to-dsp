"""Do not assume symmetric device/regulator loads on source rails."""
import json
from unittest import TestCase
from scripts.check_bmc116_rail_rc import ROOT,ref
class BMC116RailRCTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc116-rail-rc-1095.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(324,324))
        for q in r["rows"]:
            want=ref(q["hz"],q["imposed_loads_ohm"][q["driven_side"]])
            self.assertLessEqual(abs(complex(*q["actual"])-want),r["limit_v_per_v"])
            self.assertLessEqual(q["opposite_abs"],r["limit_v_per_v"])
        self.assertFalse(r["actual_regulator_input_current_device_supply_ESR_and_ground_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
