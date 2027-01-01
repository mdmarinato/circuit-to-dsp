"""Loaded opposed pan tracks and unequal imposed pairs."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_pan_dc import ROOT,divider

class BMC054PanTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-pan-dc-912.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"282ed3fade277ad8927267ba5cdda25f79152fe5340ef1ac6749f71efe75a528")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(36,36))
        self.assertEqual((divider(0),divider(.5),divider(1)),(0.,.4,1.))
        self.assertGreater(r["wrong_same_direction_error"],3.6)
        self.assertFalse(r["actual_dual_track_mechanical_taper_and_board_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
