"""Literal second-stage transfer holds only with imposed diode boundary."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc101_second_ac import ROOT

class BMC101SecondAcTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-second-ac-893.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"54dedddb2acbd201b80d3df3cf0a708a92058ee00b2b46784b8adcd92cc45598")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(81,81))
        self.assertEqual((r["literal_unloaded_resistor_ratio"],r["prose_approximation"]),(-4.7,-5))
        self.assertFalse(r["actual_zener_or_envelope_diode_state_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
