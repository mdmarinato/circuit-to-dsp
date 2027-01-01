"""Retain high-frequency refusals and null-specific comparisons."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_vcas_attenuverter_ac import ROOT, compare, ideal

class SuperVCAsAttenuverterACTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-vcas-attenuverter-ac-636.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"086bce334379330c1bf6692e24eb7f6924c8c543f6506bdfadf11460b218622d")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["passes"],r["observation_passes"]),(90,84,252))
        self.assertEqual((r["center_cases"],r["center_passes"]),(18,18))
        self.assertEqual([c["frequency_Hz"] for c in r["rows"] if not c["pass"]],[60000]*6)
        self.assertGreater(r["manufacturer_500_instead_of_original_510_mutation_V_per_V"],1e-8)
        self.assertFalse(r["actual_TL074PW_grade_and_signal_input_impedance_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_null_is_absolute(self):
        self.assertEqual(ideal(.5,10000.,60000),(0j,0j,0j))
        self.assertTrue(compare(.0005j,0j)["pass"])
        self.assertFalse(compare(.002j,0j)["pass"])
        self.assertFalse(compare(0j,1j)["pass"])
