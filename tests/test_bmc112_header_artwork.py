"""Original board label mismatch blocks physical inter-board assignment."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc112_header_artwork import ROOT
class BMC112HeaderArtworkTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc112-header-artwork-1043.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"dc3372451a3ff485b7f5b35731e0d79a25eba5ec7c24784581abeff680c49336")
        r=json.loads(raw)
        self.assertEqual((r["board_only_labels"],r["schematic_only_labels"],r["common_label_count"]),([9,11],[17,18],14))
        self.assertFalse(r["all_sixteen_labels_equal"])
        self.assertFalse(r["actual_mapping_qualified"])
        self.assertFalse(r["physical_continuity_qualified"])
