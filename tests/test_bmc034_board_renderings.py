"""Board-rendering population and explicit revision discrepancies."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc034_board_renderings import ROOT
class BMC034BoardRenderingTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc034-board-renderings-967.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"fd300b9dd4ab4dcd6fe63b4031c3dad6ee73cb14d5f3889d2e118db47af5e0f1")
        r=json.loads(raw)
        self.assertEqual(r["version1_1_visible_resistor_population"],r["version1_1_BOM_resistor_population"])
        self.assertEqual(sum(r["version1_1_visible_resistor_population"].values()),36)
        self.assertEqual(r["version1_pot_rendering"]["FMOD"],"B100K")
        self.assertEqual(r["version1_1_pot_rendering"]["FMOD"],"A100K")
        self.assertEqual(r["version1_1_BOM_pot_counts"],{"A100K":1,"B100K":3})
        self.assertIsNone(r["actual_ground_jumper_population"])
        self.assertIsNone(r["actual_fitted_tapers"])
        self.assertFalse(r["actual_copper_pin_mapping_and_continuity_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
