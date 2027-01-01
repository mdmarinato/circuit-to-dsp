"""Preserve original table bytes, including implicit C zero-initialization."""
import json
import struct
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_elf_tables import ROOT,initializer,elf_object

class SuperChorusELFTablesTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-elf-tables-802.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"af68989f1d7466bb47949bfd29f1cca5eb3f73618179165f7940763af64f7aef")
        r=json.loads(raw);s,e=r["tables"]
        self.assertEqual((s["exact_equal_elements"],e["exact_equal_elements"]),(1024,1024))
        self.assertEqual((e["explicit_initializers"],e["implicit_zero_count"]),(1021,3))
        self.assertEqual(e["zero_based_indices_of_zero_entries"],[1021,1022,1023])
        self.assertEqual(e["last_four_values"][-3:],[0,0,0])
        for a in (s,e):
            self.assertEqual(a["source_packed_sha256"],a["ELF_object_sha256"])
            self.assertTrue(a["mutated_ELF_byte_detected"])
        self.assertFalse(r["source_to_binary_whole_firmware_reproducibility_qualified"])
    def test_bounded_parser(self):
        raw,n=initializer("float table[4]={.5, .25};","table","f",4)
        self.assertEqual(n,2)
        self.assertEqual(struct.unpack("<4f",raw),(.5,.25,0,0))
        with self.assertRaises(ValueError):initializer("float table[1]={1,2};","table","f",1)
        with self.assertRaises(ValueError):elf_object(b"ELF","table",4)
