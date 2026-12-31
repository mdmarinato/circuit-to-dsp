"""Full nominal ideal DAC code sweep through translated output stage."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_output_dc import ROOT,TL072_SHA,VARIANTS,LOADS,RAILS

class LenEnvelope2OutputDCTests(TestCase):
    def test_actual_full_grid_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-output-dc-463.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"934765c8ccb2bf754491e6735af62238febebfc4d9633e88872b103ade49b7b9")
        r=json.loads(raw)
        self.assertEqual(r["model_sha256"],TL072_SHA)
        self.assertEqual(len(r["rows"]),len(VARIANTS)*len(LOADS)*len(RAILS))
        self.assertEqual(r["code_observations"],49152)
        for v in r["rows"]:
            self.assertTrue(v["pass"])
            self.assertEqual(v["codes"],4096)
            self.assertEqual(v["nonincreasing_steps"],0)
            self.assertLessEqual(v["max_ideal_error_v"],r["limit_v"])
            self.assertLessEqual(v["grid_max_error_v"],r["grid_limit_v"])
        self.assertFalse(r["DAC_actual_transfer_measured"])
        self.assertFalse(r["installed_parts_verified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
