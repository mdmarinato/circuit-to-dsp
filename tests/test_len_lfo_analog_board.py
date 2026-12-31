"""Exact legacy metadata diagnostic must preserve next anonymous electrical refusal."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_lfo_analog_board import ROOT,diagnostic_copy,HASHES


class LenLfoAnalogBoardTests(TestCase):
    def test_pinned_review_preserves_both_refusals(self):
        raw=(ROOT/"database/source-revision-audits/len-lfo-analog-board-442.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "1761fe18825af27207eb393d1516e03848b6a29679ea5259cc3d8bfda870a8b3")
        r=json.loads(raw)
        self.assertEqual(r["original_board_sha256"],HASHES["LFO-Analog.kicad_pcb"])
        self.assertEqual(r["metadata_keys_quoted"],77)
        self.assertNotEqual(r["original_board_sha256"],r["diagnostic_board_sha256"])
        self.assertEqual(r["strict_original"]["status"],"refused")
        self.assertEqual(r["diagnostic_comparison"],{"status":"refused","reason":"Anonymous electrical board pad."})
        pads=r["diagnostic_anonymous_pads"]["inventory"]
        self.assertEqual([v["reference"] for v in pads],["RV3","RV3","RV4","RV4"])
        self.assertTrue(all(v["type"]=="thru_hole" and not v["net_declaration"] for v in pads))
        self.assertTrue(r["default_gate_unchanged"])
        self.assertFalse(r["original_file_modified"])
        self.assertFalse(r["copper_continuity_verified"])
        with self.assertRaisesRegex(ValueError,"exact pinned"):
            diagnostic_copy(b"(kicad_pcb (property ki_fp_filters \"x\"))")
