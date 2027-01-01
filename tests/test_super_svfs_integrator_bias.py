"""Original isolated capacitor cannot be made a centered DC stage by invention."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_super_svfs_integrator_bias import ROOT,deck

class SuperSVFsIntegratorBiasTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-svfs-integrator-bias-618.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"1b41b1c7b02b5cf2b4847c4c0c03fceb9e992a716f76db344e9f38987fb75710")
        r=json.loads(raw);original=[v for v in r["rows"]if not v["hypothetical_return_added"]]
        alternative=[v for v in r["rows"]if v["hypothetical_return_added"]]
        self.assertEqual(len(original),3);self.assertTrue(all(not v["qualified_conditional_DC"]for v in original))
        self.assertTrue(all(v["independent_DC_target_V"]is None for v in original))
        self.assertTrue(all(not v["observed_within_linear_bound"]for v in original))
        self.assertTrue(all(v["qualified_conditional_DC"]for v in alternative))
        self.assertTrue(r["hypothetical_return_not_original"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_no_invented_source_dc_feedback(self):
        self.assertIn("Cfeedback amp summing 220p",deck("MODEL",0))
        self.assertFalse(any(s.startswith("Rhypothetical")for s in deck("MODEL",0)))
        self.assertIn("Rhypothetical amp summing 1meg",deck("MODEL",0,True))
