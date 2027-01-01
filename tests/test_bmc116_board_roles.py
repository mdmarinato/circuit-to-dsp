"""Original quad amplifier artwork differs from BOM."""
import json
from unittest import TestCase
from scripts.check_bmc116_board_roles import ROOT
from scripts.check_bmc116_intake import HASHES
class BMC116BoardRolesTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc116-board-roles-1089.json").read_text())
        self.assertEqual(r["source_pdf_sha256"],HASHES["documentation.pdf"])
        self.assertEqual((r["board_visible_quad_label"],r["bom_quad_label"]),("TL064P","TL074"))
        self.assertTrue(r["source_quad_label_conflict"])
        self.assertEqual(r["board_visible_pad_labels"][:6],r["wiring_pad_labels"][:6])
        self.assertEqual(r["board_visible_pad_labels"][-2:],["+5","GND"])
        self.assertFalse(r["actual_installed_quad_and_native_connectivity_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
