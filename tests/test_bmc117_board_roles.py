"""Visual board roles do not declare ground-plane or contact continuity."""
import json
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_bmc117_board_roles import ROOT,measure
from scripts.check_bmc117_intake import HASHES
class BMC117BoardRolesTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc117-board-roles-1107.json").read_text())
        self.assertEqual(r["source_pdf_sha256"],HASHES["documentation.pdf"])
        self.assertEqual(r["visible_named_pads_top_to_bottom"],["GD","O","CV","1V"])
        self.assertEqual(r["board_extent_author_mm"],[62,40])
        self.assertIn("TL074P",r["visible_board_device_labels"])
        self.assertNotEqual(r["schematic_regulator_label"],r["bom_regulator_label"])
        self.assertTrue(r["ground_plane_explicitly_omitted"])
        self.assertFalse(r["native_numbered_connector_mapping_verified"])
        self.assertFalse(r["physical_board_continuity_verified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory()as td:
            with self.assertRaises(ValueError):measure(td)
