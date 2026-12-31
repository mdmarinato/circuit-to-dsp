"""Original emitter resistor boundary excludes nonlinear BJT behavior."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_len_wavefolder_v1_emitter_ports import ROOT,reference,deck

class LenWavefolderV1EmitterPortsTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-wavefolder-v1-emitter-590.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6461963b2f6e2b0675ba5acb56a6f6fcf9025cfdd8be7898696864999b0ff2cc")
        r=json.loads(raw);self.assertEqual((r["cases"],r["passes"],r["observations"]),(25,25,150))
        self.assertAlmostEqual(r["wrong_resistor_error_A"],.0004)
        self.assertTrue(r["forced_emitter_terminal_voltages_not_generated"])
        self.assertFalse(r["actual_BJT_bias_and_pair_loading_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_signed_port_currents(self):
        self.assertEqual(reference(0,0),(0,0,-.0008,.0008,.0008,-.0008))
        self.assertIn("Rp vp ep 15k",deck(0,0))
        self.assertIn("Rn en vn 15k",deck(0,0))
