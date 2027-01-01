"""Finite-gain reference and exact source endpoint boundary."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc106_resonance_dc import ROOT,reference
class BMC106ResonanceDCTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc106-resonance-dc-981.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"32a3c58f832dea19b4e0ca925d078a5088ca4eb13b7cd26a420463f51abbf208")
        r=json.loads(raw)
        self.assertEqual(r["passes"],45)
        self.assertEqual(len(r["rows"]),45)
        for q in r["rows"]:
            self.assertEqual(reference(q["electrical_fraction_from_contact1"],q["forced_buffer_v"],q["output_load_ohm"]),q["expected_v"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(q["actual_v"],q["expected_v"])),r["limit_v"])
        self.assertLess(reference(0,1,100000)[2],.5)
        self.assertGreater(reference(1,1,100000)[2],1.99)
        self.assertFalse(r["actual_LED_load_and_TL064_output_impedance_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
