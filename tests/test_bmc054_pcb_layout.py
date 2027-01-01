"""Placement and external jack roles cannot identify HVOL copper connectivity."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_pcb_layout import ROOT

class BMC054PCBLayoutTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-pcb-layout-919.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"9e00526c33319522afd240f49e7c87da00c479d7cbf933708e33b9739399cabc")
        r=json.loads(raw)
        self.assertEqual(r["board_mm"],[98,40])
        self.assertEqual(r["visible_HVOL_footprint_pad_count"],6)
        self.assertEqual([r["offboard_wirepad_written_roles"][k]for k in ("HL","HR","0V")],["stereo_tip","stereo_ring","stereo_sleeve"])
        self.assertFalse(r["visible_numbered_HVOL_contacts_or_copper_paths"])
        self.assertFalse(r["right_HVOL_physical_pin_assignment_qualified"])
        self.assertFalse(r["eight_input_variant_board_netlist_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
