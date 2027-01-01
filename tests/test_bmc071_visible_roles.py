"""Preserve actual drawn latch polarity and cross-coupled pin roles."""
import json
from unittest import TestCase
from scripts.check_bmc071_visible_roles import ROOT,measure
class BMC071VisibleRolesTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc071-visible-roles-1130.json").read_text())
        self.assertEqual(r,json.loads(json.dumps(measure())))
        self.assertEqual((len(r["fixed_resistors"]),len(r["drawn_capacitors"]),len(r["diode_directions"])),(18,9,6))
        self.assertEqual(len(r["quad_visible_pin_roles"]),14)
        self.assertEqual(len(r["NOR_visible_pin_roles"]),14)
        self.assertEqual([r["NOR_visible_pin_roles"][j]for j in ("1","2","3","4","5","6")],["reset1","qbar1","q1","qbar1","q1","set1"])
        self.assertEqual(r["BOM_ceramic_alternative_f"],1e-7)
        self.assertFalse(r["installed_capacitors_powerup_state_native_jack_contacts_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
