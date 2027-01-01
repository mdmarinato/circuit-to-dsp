"""Board artwork corroborates drawing labels, not installed parts."""
import json
from unittest import TestCase
from scripts.check_bmc115_board_roles import ROOT
from scripts.check_bmc115_intake import HASHES
class BMC115BoardRolesTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc115-board-roles-1071.json").read_text())
        self.assertEqual(r["source_pdf_sha256"],HASHES["documentation.pdf"])
        self.assertEqual(r["board_visible_component_labels"],{"input_feed_ohm":120000,"internal_floor_resistor_ohm":220,"missing_bias_return_ohm":2200,"missing_feedback_cap_f":1e-10})
        self.assertEqual(list(r["board_visible_pot_labels"].values()).count("A100K"),3)
        self.assertEqual(r["bom_pot_types"]["A100K"],2)
        self.assertEqual(len(r["wirepad_roles"]),9)
        self.assertEqual(r["wirepad_roles"]["SB"],"toggle_center")
        self.assertFalse(r["fitted_pot_taper_and_installed_values_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
