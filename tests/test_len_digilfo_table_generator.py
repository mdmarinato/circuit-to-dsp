"""Original numerical table generation and endpoint identity, not firmware execution."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_digilfo_table_generator import ROOT,parse,HASHES

class LenDigiLFOTableGeneratorTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-digilfo-table-generator-567.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"96ebdb73fa5082a9cd55316f9a0b654de765d211c7b5970729e7c9b9215a8d3a")
        r=json.loads(raw);self.assertEqual(r["integer_comparisons"],1384)
        self.assertEqual(r["original_CPP_sha256"],HASHES["firmware/MakeLookupTables/MakeLookupTables.cpp"])
        self.assertEqual(r["original_header_sha256"],HASHES["firmware/DigiLFO/numtables.h"])
        self.assertEqual([r["table_stats"][x]["entries"]for x in("SineTable","FreqMapTable","LEDMapTable")],[513,615,256])
        self.assertTrue(r["all_original_integer_entries_exact"])
        self.assertEqual(r["table_stats"]["SineTable"]["first"],r["table_stats"]["SineTable"]["last"])
        self.assertTrue(r["table_stats"]["FreqMapTable"]["nondecreasing"]);self.assertTrue(r["table_stats"]["LEDMapTable"]["nondecreasing"])
        self.assertFalse(r["author_visual_studio_2019_build_verified"]);self.assertFalse(r["AVR_firmware_execution_verified"])
    def test_malformed_table_refused(self):
        with self.assertRaises(ValueError):parse("SineTable[] = {0,1};")
        with self.assertRaises(ValueError):parse("SineTable[] = {foo};")
