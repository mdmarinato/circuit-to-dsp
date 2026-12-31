"""Visible source 510 ohms is not silently replaced by manufacturer 500."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_super_svfs_vca_input import ROOT,reference,deck

class SuperSVFsVCAInputTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-svfs-vca-input-617.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ad1f4a63f82d2c1bf03df894e5561ecce197364c0c0db58de98fd476a954e0fa")
        r=json.loads(raw);self.assertEqual((r["cases"],r["passes"]),(36,36))
        self.assertGreater(r["manufacturer_500_ohm_substitution_error_V"],.0002)
        self.assertTrue(r["control_port_5k_not_assumed_as_signal_input_load"])
        self.assertFalse(r["actual_V2164_input_impedance_and_native_pin_mapping_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_exact_source_values(self):
        self.assertIn("Rstab vcain captop 510",deck(1000))
        self.assertIn("Cstab captop 0 560p",deck(1000))
        self.assertLess(abs(reference(100,20)[0]),abs(reference(100000,20)[0]))
