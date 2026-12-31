"""Translated op-amps retain original ideal-stability and wideband refusals."""
import json,collections
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_svfs_fixed_translated_loop import ROOT,translated_deck

class SuperSVFsTranslatedLoopTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-svfs-fixed-translated-loop-622.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b54d31829ddb87e63bcb0e7554995119fdc1f80115d1b2c5d850dfe5ba148bf7")
        r=json.loads(raw);self.assertEqual((r["cases"],r["case_passes"],r["observations"],r["passes"]),(15,0,648,456))
        self.assertEqual(sum(not v["prior_ideal_stable"]for v in r["rows"]),3)
        bad=[o for v in r["rows"]for o in v["observations"]if not o["pass"]]
        self.assertEqual(collections.Counter(o["frequency_hz"]for o in bad),{20000:48,40000:72,60000:72})
        self.assertFalse(r["actual_closed_loop_stability_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_same_ideal_chip_boundary(self):
        t=translated_deck("MODEL",-20,.5)
        self.assertIn("Xbp 0 bpminus vp vn bp TL074",t)
        self.assertIn("Fvca1 0 bpminus Vsense1 0.10000000000000001",t)
        self.assertNotIn("Ebp bp",t)
