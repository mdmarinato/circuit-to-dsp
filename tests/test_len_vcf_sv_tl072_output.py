"""Actual translated single op-amp output diagnostics with forced chip ports."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf_sv_tl072_output import ROOT,TL072_SHA

class LenVCFSVTL072OutputTests(TestCase):
    def test_actual_translated_output_population(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf-sv-tl072-output-472.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"706944f6ddb75b554e7e1a39971323c84ec854546184660470f129d36b31ebba")
        r=json.loads(raw)
        self.assertEqual(r["original_attempt"],"original_execution_refused")
        self.assertEqual(r["model_sha256"],TL072_SHA)
        self.assertEqual(len(r["rows"]),840)
        self.assertEqual(sum(v["zero_target"] for v in r["rows"]),476)
        self.assertTrue(all(v["pass"] for v in r["rows"]))
        self.assertFalse(r["CEM3320_outputs_qualified"])
        self.assertFalse(r["exact_packaged_TL072BCP_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
