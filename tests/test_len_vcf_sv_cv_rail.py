"""Separate diagnostic supply headroom with original refusals retained."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf_sv_cv_rail import ROOT,PRIOR_SHA

class LenVCFSVCVRailTests(TestCase):
    def test_actual_separate_rail_diagnostic(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf-sv-cv-rail-476.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"29165280ca029ff05b187ffce971ed2cf25615cae0d7049f075adf257d1f274e")
        d=json.loads(raw)
        self.assertEqual(d["prior_receipt_sha256"],PRIOR_SHA)
        self.assertEqual(len(d["rows"]),31)
        self.assertEqual(sum(v["pass_diagnostic_only"] for v in d["rows"]),11)
        self.assertEqual(sum(v["pass_diagnostic_only"] and not v["prior_ideal_beyond_12V"] for v in d["rows"]),3)
        self.assertEqual(sum(v["ideal_beyond_diagnostic_15V"] for v in d["rows"]),12)
        self.assertTrue(all(not v["prior_pass"] for v in d["rows"]))
        self.assertEqual(d["panel_and_trim_supply_unchanged_v"],12)
        self.assertEqual(d["diagnostic_macro_supply_v"],15)
        self.assertFalse(d["actual_original_circuit_repaired"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
