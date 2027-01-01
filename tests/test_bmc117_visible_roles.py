"""Receipt checks keep visible role mapping distinct from PCB verification."""
import json
from unittest import TestCase
from scripts.check_bmc117_visible_roles import ROOT,measure
class BMC117VisibleRolesTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc117-visible-roles-1100.json").read_text())
        self.assertEqual(r,json.loads(json.dumps(measure())))
        self.assertEqual((len(r["fixed_resistors"]),len(r["capacitors"]),len(r["potentiometers"])),(15,9,4))
        self.assertEqual(set(r["quad_visible_pin_roles"]),set(map(str,range(1,15))))
        self.assertEqual(r["PIC_visible_pin_roles"]["4"],"visible_unwired_stub")
        self.assertEqual(r["PIC_visible_pin_roles"]["5"],"visible_unwired_stub")
        for k in ("power_connector_numbered_roles_known","physical_no_connect_on_PIC_pins_4_5_proven","native_board_complete","whole_circuit_DSP_qualified"):
            self.assertFalse(r[k])
