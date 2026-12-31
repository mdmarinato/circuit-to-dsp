"""Explicit legacy DAC alias and unannotated capacitor identity boundary."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_digilfo_literal_pins import ROOT,DAC_SHA,DAC_COMMIT,aliases

class LenDigiLFOLiteralPinsTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-digilfo-literal-pins-564.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"3085bce5453d03dc3292daee54f5d616e2b789c5fbc68ef44a99fbe62a636c6f")
        r=json.loads(raw);self.assertEqual(r["official_DAC_symbol_sha256"],DAC_SHA);self.assertEqual(r["official_DAC_symbol_commit"],DAC_COMMIT)
        p=r["literal_pin_geometry"];self.assertEqual((p["pin_declarations"],p["nonpower_pin_declarations"],p["power_pin_declarations"]),(279,232,47))
        self.assertEqual(p["unannotated_pin_stamp_identities"],["610DAFA9","610DB012"]);self.assertEqual(p["repeated_identity_pins"],[])
        self.assertEqual(p["coincident_pin_coordinate_groups"],5)
        self.assertEqual({(x["reference"],x["official_external_alias"])for x in p["pins"]if x["official_external_alias"]},{("U3","MCP4802"),("U4","MCP4801")})
        self.assertFalse(r["author_exact_DAC_library_verified"]);self.assertFalse(r["net_connectivity_certified"])
    def test_alias_resolution_refuses_duplicate(self):
        sample=b"DEF A U 0 0 Y Y 1 F N\nALIAS A1 A2\nENDDEF\n"
        self.assertEqual(aliases(sample),{"A1":"A","A2":"A"})
        with self.assertRaises(ValueError):aliases(sample+b"DEF B U 0 0 Y Y 1 F N\nALIAS A1\nENDDEF\n")
