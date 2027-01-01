"""Held-out high-amplitude engineering stimuli do not imply analog DAC proof."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_archived_holdout import ROOT,FRAMES,PROFILES,stimulus
class SuperChorusArchivedHoldoutTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-archived-holdout-811.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5905e277bc1e6353f48e291634cb51338c50d2e2914406f862c170e8d0bdd5f5")
        r=json.loads(raw)
        self.assertEqual((r["scalar_comparisons"],r["matches"],r["fully_matching_profiles"]),(1464000,1464000,6))
        self.assertEqual((r["derived_DAC_code_comparisons"],r["derived_DAC_code_matches"]),(183000,183000))
        self.assertEqual([tuple(x["profile"])for x in r["rows"]],list(PROFILES))
        self.assertEqual(sum(x["archive_clamped_frames"]for x in r["rows"]),6343)
        self.assertTrue(all(x["ring_wraps"]==2 and x["matches_by_probe"]==[FRAMES]*8 for x in r["rows"]))
        self.assertFalse(r["actual_DAC_register_or_analog_output_qualified"])
    def test_stimulus(self):
        x=stimulus()
        self.assertEqual(len(x),FRAMES)
        self.assertEqual((min(v for v,_ in x),max(v for v,_ in x)),(-2048,2047))
        self.assertTrue(all(v==0 for v,_ in x[24000:]))
