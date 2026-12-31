"""Unchanged original Quad VCA DRC, including starved thermal and parity."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vca4_drc import ROOT,REVISION

class LenVCA4DRCTests(TestCase):
    def test_original_board_drc(self):
        raw=(ROOT/"database/source-revision-audits/len-vca4-drc-482.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"2e1a1922f1eab1c5b5fdcfe2c9bc8eb72ab5ed1968ca0c346ab8cb63b8156c68")
        d=json.loads(raw);r=d["result"]
        self.assertEqual(d["source_revision"],REVISION)
        self.assertEqual(r["exit_code"],5)
        self.assertEqual([r["groups"][k]["count"] for k in ("violations","unconnected_items","schematic_parity")],[124,43,218])
        self.assertIn({"type":"starved_thermal","severity":"error","count":1},r["groups"]["violations"]["types"])
        self.assertEqual(len(r["ignored_checks"]),6)
        self.assertFalse(r["copper_certified"])
        self.assertFalse(d["source_certified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
