"""Exact ELF copies and a distinct raw BIN remain separate source assets."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_archive import ROOT,FUNCTIONS
class SuperRoomArchiveTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-archive-820.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"0151bc30a8d95dbe13faf736d341e113ee3101c701aee2758615b51c1c828962")
        r=json.loads(raw)
        self.assertTrue(r["whole_ELF_equal"])
        self.assertFalse(r["BIN_payload_equal"])
        self.assertEqual((r["ELF_load_image_bytes"],r["archived_BIN_bytes"],r["overlapping_different_byte_positions"]),(19184,19548,17130))
        self.assertEqual(r["matched_listing_rows"],194)
        self.assertEqual({v["function"]:tuple(v["range"])for v in r["selected_function_literal_and_instruction_rows"]},FUNCTIONS)
        self.assertTrue(r["opcode_tamper_detected"])
        self.assertFalse(r["source_to_binary_reproducibility_qualified"])
