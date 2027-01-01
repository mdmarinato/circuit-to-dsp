"""Loaded blend candidate family response and null guards."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc062_loaded_tl074 import ROOT,compare

class BMC062LoadedTL074Test(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc062-loaded-tl074-657.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5bf455ab661e1542170f63558e557f8fe911c7bfbbb9df8b6101919d4828f00e")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["passes"],r["observation_passes"]),(432,360,1972))
        self.assertEqual((r["null_observations"],r["null_observation_passes"]),(756,748))
        self.assertEqual({v["frequency_Hz"]for v in r["rows"]if not v["pass"]},{40000,60000})
        self.assertFalse(r["actual_TL074_grade_and_installed_feedback_and_pot_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_null_not_relative(self):
        self.assertTrue(compare(.0005j,0.)["pass"])
        self.assertFalse(compare(.002j,0.)["pass"])
