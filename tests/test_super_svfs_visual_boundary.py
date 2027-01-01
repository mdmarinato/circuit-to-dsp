"""Visible U6 discrepancy must not be repaired or substituted."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_super_svfs_visual_boundary import ROOT,CHANNELS

class SuperSVFsVisualBoundaryTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-svfs-visual-boundary-605.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"098df5c28c537e0409ac42573ac354de1887b8e2b0219b9e820d50cf172cd8f1")
        r=json.loads(raw);self.assertEqual(r["PDF_IC_refs_absent_from_BOM"],["U6"])
        self.assertEqual(r["BOM_IC_orderables"]["U3"],"V2164")
        self.assertEqual(len(r["negative_controls"]),2)
        self.assertTrue(r["unshown_resistor_capacitor_and_pin_numbers_not_invented"])
        self.assertFalse(r["native_graph_and_BOM_revision_equivalence_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_visual_channel_order(self):
        self.assertEqual(CHANNELS["A"]["signal_path_units"],["U5.2","U5.1","U3.1","U5.4","U3.2","U5.3"])
        self.assertEqual(CHANNELS["B"]["signal_path_units"],["U6.3","U6.4","U3.4","U6.1","U3.3","U6.2"])
