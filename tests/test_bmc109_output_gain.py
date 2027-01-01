"""Literal noninverting gain is not silently replaced by prose ratio."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc109_output_gain import ROOT,reference
class BMC109OutputGainTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc109-output-gain-1005.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"fadcb761757c5ef014e73c2b34e7dd1cb019fd9efe964a4c126b07af4e6fd0a6")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(15,15))
        self.assertEqual((r["literal_ideal_gain"],r["source_prose_gain"]),(3.2,2.2))
        for q in r["rows"]:
            self.assertLessEqual(max(abs(x-y)for x,y in zip(q["actual_v"],reference(q["imposed_clip_v"],q["load_ohm"]))),r["limit_v"])
        self.assertGreater(max(q["prose_gain_error_v"]for q in r["rows"]),2.19)
        self.assertFalse(r["actual_LED_drop_and_TL072_headroom_qualified"])
