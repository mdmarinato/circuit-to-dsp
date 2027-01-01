"""Preserve original forced diode branch and finite ideal error refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc021_forced_rectifier import ROOT,reference,deck

class BMC021ForcedRectifierTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc021-forced-rectifier-843.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"3ae651605ae681a2e978e9eb2f9ae2bfc32944feea76975a84de6445d9864f50")
        r=json.loads(raw)
        self.assertEqual((r["tested"],r["passes"],r["zero_branch_refusals"]),(18,15,3))
        self.assertEqual(sum(not q["numeric_pass"]for q in r["rows"]if "numeric_pass"in q),3)
        self.assertGreater(r["wrong_feedback_error_v"],1.)
        self.assertTrue(r["hypothetical_forced_drops_not_device_models"])
        self.assertFalse(r["actual_diodes_or_opamp_dynamics_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_negative_absolute_and_exact_zero_refusal(self):
        self.assertEqual(reference(-1.,.6)[-1],-1.)
        self.assertEqual(reference(1.,.6)[-1],-1.)
        self.assertIsNone(reference(0.,.6))
        with self.assertRaises(ValueError):deck(0.,.6)
