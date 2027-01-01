"""Visual artwork can corroborate but not replace installed-component proof."""
import json
from unittest import TestCase
from scripts.check_bmc071_board_population import ROOT
from scripts.check_bmc071_intake import HASHES
class BMC071BoardPopulationTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc071-board-population-1140.json").read_text())
        self.assertEqual(r["source_pdf_sha256"],HASHES["documentation.pdf"])
        self.assertEqual(len(r["visible_ceramic_artwork_labels"]),7)
        self.assertEqual(set(r["visible_ceramic_artwork_labels"].values()),{".01"})
        self.assertEqual(r["source_BOM_ceramic_f"],1e-7)
        self.assertTrue(r["artwork_corroborates_schematic_not_BOM"])
        self.assertTrue(r["ground_plane_explicitly_omitted"])
        self.assertFalse(r["installed_value_readable_from_photo"])
        self.assertFalse(r["native_contact_numbering_and_continuity_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
