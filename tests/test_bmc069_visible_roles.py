"""Keep six three-role jacks and four active trigger branches distinct."""
import json
from unittest import TestCase
from scripts.check_bmc069_visible_roles import ROOT,measure
class BMC069VisibleRolesTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc069-visible-roles-1110.json").read_text())
        self.assertEqual(r,json.loads(json.dumps(measure())))
        self.assertEqual((len(r["resistors"]),len(r["capacitors"]),len(r["diode_directions"])),(20,6,8))
        self.assertEqual(len(r["quad_visible_pin_roles"]),14)
        self.assertEqual(len(r["source_jack_functional_roles"]),6)
        self.assertEqual(r["source_jack_functional_roles"]["IN2"]["W"],"IN1_tip")
        self.assertEqual(sum(q["W"]=="visible_open_stub"for q in r["source_jack_functional_roles"].values()),5)
        self.assertEqual(len(r["visible_power_header_roles"]),10)
        self.assertFalse(r["physical_jack_contact_pin_mapping_verified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
