"""Preserve six ladder branches and termination, absent contacts and source pin conflict."""
import json
from unittest import TestCase
from scripts.check_bmc077_visible_roles import ROOT,measure
class BMC077VisibleRolesTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc077-visible-roles-1155.json").read_text())
        self.assertEqual(r,json.loads(json.dumps(measure())))
        self.assertEqual((len(r["fixed_resistors"]),len(r["capacitors"]),len(r["diode_directions"])),(22,5,6))
        self.assertEqual(len(r["CD4050_visible_numbered_roles"]),14)
        self.assertEqual(r["CD4050_pins_not_drawn"],[13,16])
        self.assertEqual(r["TL072_visible_numbered_roles"]["7"],"visible_unwired_stub")
        self.assertIn(["ladder_termination",200000,"ladder6","gnd"],r["fixed_resistors"])
        self.assertEqual(r["source_trim"]["visible_roles"],["minus_feedback","amp_out_wiper","amp_out_strapped_end"])
        self.assertFalse(r["actual_native_NC_and_continuity_proven"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
