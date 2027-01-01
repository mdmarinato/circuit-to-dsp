"""Original visual labels corroborate schematic, not fitted IC identity."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc107_board_artwork import ROOT
class BMC107BoardArtworkTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc107-board-artwork-1001.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"eb53eb5712777283141b515e15be2ad197a19b1eaad565ba374f1c62f589be4e")
        r=json.loads(raw)
        self.assertEqual(r["board_visual_labels"]["dual"],"TL062P")
        self.assertEqual(r["BOM_dual"],"TL022")
        self.assertEqual(r["schematic_wirepad_role_matches"],11)
        self.assertEqual(len(r["wirepad_to_jack_tip_roles"]),10)
        self.assertTrue(r["CV1_CV2_switch_roles_ground"])
        self.assertIsNone(r["actual_dual_device"])
        self.assertFalse(r["assembled_dual_marking_readable"])
        self.assertFalse(r["actual_jack_numbered_pins_and_PCB_copper_continuity_qualified"])
