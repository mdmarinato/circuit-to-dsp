"""Independent finite gain explains, but does not erase, original refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc082_finite_core_replay import ROOT
class BMC082FiniteCoreTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc082-finite-core-replay-973.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"904377386c98376f81a699720c0430a40294fa03b3adb33658a27e0bb0b958d1")
        r=json.loads(raw)
        self.assertEqual((r["finite_passes"],len(r["rows"]),r["original_infinite_refusals"],r["original_rail_refusals"]),(60,60,6,6))
        self.assertTrue(all(q["max_finite_error_v_or_a"]<=r["limit_v_or_a"]for q in r["rows"]))
        self.assertFalse(r["actual_TL074_and_diode_model_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
