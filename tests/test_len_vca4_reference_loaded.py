"""Fixed-25 C normalized model diagnostic, original vendor refusal retained."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vca4_reference_loaded import ROOT,MODEL_SHA,TL074_SHA

class LenVCA4LoadedReferenceTests(TestCase):
    def test_loaded_reference_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-vca4-reference-loaded-490.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e447732048ca79a6089fe50adf1b3dc0f6c88a8f680a65598163f9c4ef009718")
        r=json.loads(raw)
        self.assertEqual(r["model_member_sha256"],MODEL_SHA)
        self.assertEqual(r["control_model_sha256"],TL074_SHA)
        self.assertEqual(r["native_attempt"]["status"],"refused")
        self.assertEqual(len(r["results"]),12)
        self.assertTrue(all(v["observation"]["status"]=="observed" for v in r["results"]))
        self.assertEqual(sum(v["diagnostic_consistent"] for v in r["results"]),8)
        self.assertTrue(all(not v["diagnostic_consistent"] for v in r["results"] if v["model_TOL"]==-1))
        self.assertTrue(all(v["max_KCL_error_A"]<r["KCL_limit_A"] for v in r["results"]))
        self.assertFalse(r["actual_reference_in_circuit_qualified"])
        self.assertFalse(r["actual_SSI2164_gain_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
