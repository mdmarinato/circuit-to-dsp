"""Offline block observations never qualify a device callback."""
import json,math,statistics
from hashlib import sha256
from collections import Counter
from unittest import TestCase
from scripts.check_len_filter2_phase_major_block_timing import ROOT,BLOCKS,FRAMES,BASE

class Filter2BlockTimingTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-phase-major-block-timing-613.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f4c146f0adf287812ea199393f4f591384be4a6fb3dd0de78d52ffe33286ac51")
        r=json.loads(raw);self.assertEqual(r["blocks"],list(BLOCKS));self.assertEqual(len(r["rows"]),24)
        missed=Counter()
        for v in r["rows"]:
            t=v["elapsed_seconds"];self.assertEqual(len(t),FRAMES//v["block_frames"])
            deadline=v["block_frames"]/BASE
            self.assertEqual(v["over_deadline_blocks"],sum(x>deadline for x in t))
            self.assertEqual(v["median_seconds"],statistics.median(t))
            self.assertEqual(v["p95_seconds"],sorted(t)[math.ceil(len(t)*.95)-1])
            self.assertEqual(v["max_seconds"],max(t))
            missed[v["layout"]]+=v["over_deadline_blocks"]
        self.assertEqual(missed,{"historical":79,"phase_major":60})
        for mode in ("lp","bp","hp"):
            self.assertEqual(len({v["raw_output_sha256"]for v in r["rows"]if v["mode"]==mode}),1)
        self.assertFalse(r["paced_callback"]);self.assertFalse(r["real_time_qualified"])
