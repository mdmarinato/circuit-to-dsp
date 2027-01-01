"""Portable C++ candidate exact held-out traces, not a plugin claim."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_portable_cpp import ROOT,PROFILES,FRAMES
class SuperChorusPortableCppTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-portable-cpp-812.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"3a98126f30babd46d46171721d19c15a1e77dc519aece0c6d4d87072011e7590")
        r=json.loads(raw)
        self.assertEqual((r["scalar_comparisons"],r["matches"],r["byte_identical_profiles"]),(1464000,1464000,6))
        self.assertEqual([tuple(x["profile"])for x in r["rows"]],list(PROFILES))
        for x in r["rows"]:
            self.assertEqual(x["matches_by_probe"],[FRAMES]*8)
            self.assertEqual(x["portable_trace_sha256"],x["ELF_trace_sha256"])
        self.assertTrue(r["outside_input_refused"])
        self.assertFalse(r["native_plugin_ABI_or_realtime_qualified"])
