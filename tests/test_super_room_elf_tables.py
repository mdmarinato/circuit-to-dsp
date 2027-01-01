"""Preserve original implicit zero lookup values and raw-code boundaries."""
import json
import struct
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_elf_tables import ROOT, initializer

class SuperRoomElfTablesTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-elf-tables-824.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7af43ddb5d107738f0633a4ddfb792828a4574357e14e5ba8b7a1777a04b06b3")
        r=json.loads(raw)
        self.assertEqual(sum(t["exact_equal_elements"] for t in r["tables"]),2048)
        for t in r["tables"]:
            self.assertEqual(t["source_packed_sha256"],t["ELF_object_sha256"])
            self.assertTrue(t["mutated_ELF_byte_detected"])
        self.assertEqual(r["tables"][1]["explicit_initializers"],1021)
        self.assertEqual(r["zero_expo_indices"],[1021,1022,1023])
        self.assertEqual(r["size_control_raw_codes_mapping_zero"],[1022,1023])
        self.assertEqual(r["HP_LP_control_raw_codes_mapping_zero"],[1021,1022,1023])
        self.assertEqual(r["size_map_index_bounds"],[102,1022])
        self.assertFalse(r["actual_ADC_knob_range_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_initializer_preserves_implicit_zero_and_refuses_overflow(self):
        packed,count=initializer("float a[1024] = {0.5f, 1.0f};","a","f")
        self.assertEqual(count,2)
        self.assertEqual(struct.unpack("<1024f",packed),(0.5,1.0)+(0.0,)*1022)
        with self.assertRaises(ValueError):
            initializer("float a[1024] = {"+",".join(["1.0f"]*1025)+"};","a","f")
