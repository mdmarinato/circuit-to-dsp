"""Conditional joined path holdouts retain original numerical boundaries."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc101_joined_ac import ROOT,joined

class BMC101JoinedAcTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-joined-ac-900.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"02cc9bbad78d520690f69175a74a88e45fb5d9739897aa14bba984059c6e0a6a")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["observation_count"]),(486,486,1944))
        self.assertEqual(r["limit_v_per_v"],1e-7)
        self.assertEqual(r["conditioning_receipt_sha256"],sha256((ROOT/"database/source-revision-audits/bmc101-gain-conditioning-899.json").read_bytes()).hexdigest())
        self.assertTrue(r["original_first_stage_refusals_retained"])
        self.assertFalse(r["actual_capsule_TL074_clipping_envelope_and_hardware_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertIn("Rfeedback2 minus2 out2 47k",joined(.43,4700.,47000.))
