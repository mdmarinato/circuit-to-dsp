"""Preserve original uncentered bias and separately authored control."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf4p_input_bias import ROOT,TL074_SHA


class LenVCF4PInputBiasTests(TestCase):
    def test_original_follower_refusal(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf4p-input-bias-526.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f100a70dedd2b6907b34f2f098819b1d340f95067f54e3bd2d7cc08f87388606")
        r=json.loads(raw)
        self.assertEqual(r["model_sha256"],TL074_SHA)
        self.assertEqual((r["original_centered_passes"],r["diagnostic_centered_passes"]),(0,3))
        self.assertFalse(r["original_explicit_DC_return_after_C7_present"])
        self.assertFalse(r["diagnostic_is_original_source_component"])
        for row in r["rows"]:
            self.assertEqual(row["observation"]["status"],"observed")
            out=row["observation"]["values"][1]
            if row["authored_non_source_return_present"]:self.assertLess(abs(out),.01)
            else:self.assertLess(out,-10)
        self.assertFalse(r["hardware_fault_proven"])
        self.assertFalse(r["actual_original_input_buffer_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
