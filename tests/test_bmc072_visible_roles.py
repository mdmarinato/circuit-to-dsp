"""Visible LM339/4081 pin roles preserve unused logic section and header ambiguity."""
import json
from unittest import TestCase
from scripts.check_bmc072_visible_roles import ROOT,measure
class BMC072VisibleRolesTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc072-visible-roles-1144.json").read_text())
        self.assertEqual(r,json.loads(json.dumps(measure())))
        self.assertEqual((len(r["fixed_resistors"]),len(r["drawn_capacitors"]),len(r["diode_directions"]),len(r["jack_functional_roles"])),(21,4,7,7))
        self.assertEqual(len(r["LM339_visible_numbered_roles"]),14)
        self.assertEqual(r["CD4081_visible_numbered_roles"]["11"],"visible_unwired_stub")
        self.assertEqual(r["CD4081_visible_numbered_roles"]["12"],"gnd")
        self.assertEqual(r["CD4081_visible_numbered_roles"]["13"],"gnd")
        self.assertFalse(r["power_header_negative_group_native_no_connect_proven"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
