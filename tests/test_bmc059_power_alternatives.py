"""Preserve both conflicting bypass values and independent load cases."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc059_power_alternatives import ROOT,BYPASS,LOADS,RAILS,FREQS
class BMC059PowerTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc059-power-alternatives-957.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"3085221f1f081472e586aee95c36ba89c0a7f67804663eb94e81f0c7593e7ec3")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(216,216))
        self.assertEqual(len({(q["source_alternative"],q["forced_rail_v"],q["driven_rail"],q["imposed_rail_load_ohm"],q["frequency_hz"])for q in r["rows"]}),len(BYPASS)*len(RAILS)*2*len(LOADS)*len(FREQS))
        self.assertIsNone(r["actual_bypass_f"])
        self.assertFalse(r["actual_package_dynamic_supply_and_ground_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
