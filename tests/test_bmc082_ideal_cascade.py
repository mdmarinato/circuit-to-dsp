"""All eight imposed normal contact masks with four separately loaded ideal paths."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc082_ideal_cascade import ROOT,MASKS
class BMC082CascadeTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc082-ideal-cascade-975.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"2fa4de6d2cf88bdb62c2b1bbe93cef935a52a63451d536d6c2ae0df594b80740")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"]),r["frames_per_case"]),(8,8,2048))
        self.assertEqual({tuple(q["normal_contact_mask"])for q in r["rows"]},set(MASKS))
        self.assertTrue(all(len(q["peak_outputs_v"])==4 for q in r["rows"]))
        self.assertFalse(r["actual_diode_opamp_jack_and_coupling_bias_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
