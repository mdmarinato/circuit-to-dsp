"""The artwork and parts list disagree; do not choose an installed part."""
import json
from unittest import TestCase
from scripts.check_bmc114_board_roles import ROOT
from scripts.check_bmc114_intake import HASHES
class BMC114BoardRolesTests(TestCase):
    def test_source_receipt_and_wiring_roles(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc114-board-roles-1055.json").read_text())
        self.assertEqual(r["source_pdf_sha256"],HASHES["documentation.pdf"])
        self.assertEqual(r["board_visible_dual_label"],"TL062P")
        self.assertEqual(r["bom_dual_label"],"TL072")
        self.assertTrue(r["dual_label_conflict"])
        self.assertEqual(r["board_visible_wirepads"],{"IN":"input_tip","0V":"jack_sleeve_ground","PCV":"break_cv_tip","OUT":"output_tip"})
        self.assertEqual(r["board_visible_power_connector_roles"],["+V","GND","GND","-V"])
        self.assertFalse(r["actual_installed_dual_opamp_and_numbered_jack_pins_qualified"])
        self.assertFalse(r["native_pcb_continuity_and_whole_circuit_qualified"])
