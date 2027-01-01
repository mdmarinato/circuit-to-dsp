"""Reconcile the source count without inventing package reference designators."""
import json
from unittest import TestCase
from scripts.check_bmc114_visible_roles import ROOT,measure
class BMC114VisibleRolesTests(TestCase):
    def test_source_counts_and_roles(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc114-visible-roles-1046.json").read_text())
        self.assertEqual(r,measure())
        self.assertEqual(sum(r["drawn_resistor_counts"].values()),28)
        self.assertEqual(sum(r["drawn_pot_tracks"].values()),8)
        self.assertEqual(sum(r["drawn_capacitors"].values()),12)
        self.assertEqual([x["label"]for x in r["bands"]],[2,1,0,-1,-2])
        self.assertEqual(r["bands"][2]["lower"],"negative_1of3")
        self.assertEqual(r["common_pin1_bus"],"differential_minus")
        self.assertEqual(r["common_pin3_bus"],"differential_plus")
        self.assertFalse(r["package_section_assignment_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
