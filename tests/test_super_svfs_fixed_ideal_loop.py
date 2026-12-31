"""Conditional linear VCA loop keeps stability refusals and native gaps."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_super_svfs_fixed_ideal_loop import ROOT,coefficients,deck,p_ratio

class SuperSVFsIdealLoopTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-svfs-fixed-ideal-loop-621.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"34eefd92a4cde6133fbba39860b59aafe2fb994485ed59860794c114267254d8")
        r=json.loads(raw);self.assertEqual((r["cases"],r["case_passes"],r["conditional_unstable_cases"]),(15,12,3))
        self.assertEqual((r["linear_reference_passes"],r["linear_reference_cases"]),(135,135))
        self.assertEqual({v["conditional_RES_electrical_fraction"]for v in r["rows"]if not v["case_pass"]},{0})
        self.assertGreater(r["wrong_first_feed_cap_error_V"],.0004)
        self.assertFalse(r["actual_V2164_and_TL074PW_and_zener_models_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_original_values(self):
        self.assertEqual(p_ratio(0),0);self.assertEqual(p_ratio(1),1)
        self.assertLess(coefficients(-40,0)[-1][1],0)
        self.assertIn("Cfeed1 hp in1 10p",deck(-20,.5))
        self.assertIn("Rstab1 in1 comp1 510",deck(-20,.5))
