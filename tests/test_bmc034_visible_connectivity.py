"""Partial inventory preserves both clock revisions and unknown second filter."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc034_visible_connectivity import ROOT
class BMC034ConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc034-visible-connectivity-960.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d27c3ca654ceb128b90dd5fc32e415d15c3d7f0fafbe6a783a443848e764359e")
        r=json.loads(raw)
        self.assertEqual(r["visible_logical_terminal_incidence_counts"],{"version1":139,"version1_1":139})
        self.assertEqual(r["LF347_numbered_visible"]["12"],"CT")
        self.assertEqual(r["LF347_numbered_visible"]["13"],"threshold")
        self.assertEqual(r["DG202_prose_only_controls"],{"8":"switch_command","9":"switch_command"})
        self.assertEqual(r["DG202_other_signal_pins_not_drawn"],[6,7,10,11])
        self.assertTrue(r["DG202_pin12_not_drawn"])
        self.assertEqual(r["TL072_visible_power_roles"],{"8":"vp","4":"vn"})
        self.assertFalse(r["other_filter_signal_pin_mapping_qualified"])
        self.assertIsNone(r["actual_first_board_ground_jumper_population"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
