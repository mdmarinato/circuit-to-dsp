"""Literal BMC101 role inventory guard."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc101_visible_connectivity import ROOT,R,C,POTS,D,MIC,IC,X1,J1,PADS,verify

class BMC101VisibleTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-visible-connectivity-890.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"bf9bed356306d8e037929a5ea15494c7454fb84d5fab1793562ae43585fe9dc7")
        r=json.loads(raw)
        self.assertEqual((r["logical_terminal_incidences"],verify(R,C,POTS,D,MIC,IC,X1,J1,PADS)),(103,103))
        self.assertEqual(r["explicit_unconnected_gain_contact"],"gain.3")
        self.assertEqual(r["literal_resistor_population"]["100000"],2)
        self.assertEqual(r["literal_resistor_population"]["10000"],2)
        mutant={k:dict(v)for k,v in POTS.items()};mutant["gain"]["3"]="stage1_out"
        with self.assertRaises(ValueError):verify(R,C,mutant,D,MIC,IC,X1,J1,PADS)
        self.assertFalse(r["native_board_pin_remap_and_continuity_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
