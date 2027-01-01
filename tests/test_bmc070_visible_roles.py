"""Keep the common input node and explicit power variant distinct."""
import json
from unittest import TestCase
from scripts.check_bmc070_visible_roles import ROOT,measure
class BMC070VisibleRolesTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc070-visible-roles-1120.json").read_text())
        self.assertEqual(r,json.loads(json.dumps(measure())))
        self.assertEqual((len(r["fixed_resistors"]),len(r["capacitors"]),len(r["pots"])),(16,6,2))
        self.assertEqual(len(r["quad_visible_pin_roles"]),14)
        self.assertEqual(len(r["eurorack_visible_numbered_roles"]),10)
        self.assertEqual(r["source_named_wiring_pads"]["T"],"trigger_sense_direct")
        self.assertEqual(r["output_series_15v_alternative_ohm"],3300)
        self.assertTrue(r["source_ground_plane_omitted"])
        self.assertFalse(r["MOTM_pin_numbers_proven"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
