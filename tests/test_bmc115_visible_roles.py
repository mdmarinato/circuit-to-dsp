"""Source-only roles preserve all literal BOM/topology conflicts."""
import json
from unittest import TestCase
from scripts.check_bmc115_visible_roles import ROOT,measure
class BMC115VisibleRolesTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc115-visible-roles-1064.json").read_text())
        self.assertEqual(r,json.loads(json.dumps(measure())))
        self.assertEqual((r["drawn_resistor_count"],r["drawn_cap_count"],len(r["series_diode_directions"])),(29,14,14))
        self.assertEqual(r["drawn_pot_types"],{"A100K":3,"B100K":2})
        self.assertEqual(r["bom_pot_types"],{"A100K":2,"B100K":3})
        self.assertEqual(r["switch_roles"],{"SA":"res_second_minus","SB":"external_feed","SC":"res_first_minus"})
        self.assertEqual(set(r["quad_opamp_visible_pins"]),set(str(i)for i in range(1,15)))
        self.assertEqual(r["source_cross_cap_f"],r["source_parent_cross_cap_f"]/10)
        self.assertTrue(r["drawing_control_sum_shunt_absent"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
