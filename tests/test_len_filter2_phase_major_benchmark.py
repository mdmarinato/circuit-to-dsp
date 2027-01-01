"""Timing gate is preregistered; measured target refusals remain explicit."""
from hashlib import sha256
import json,statistics
from unittest import TestCase
from scripts.check_len_filter2_phase_major_benchmark import ROOT,ACCEPT_MIN_SPEEDUP,REPEATS

class PhaseMajorBenchmarkTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-phase-major-benchmark-608.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"a7275507ef8c9537ef725fb4b07bbcac16ccb22e5cd206f245074f13565aae09")
        r=json.loads(raw);self.assertEqual(r["minimum_speedup_target"],ACCEPT_MIN_SPEEDUP)
        self.assertEqual(r["paired_runs_per_mode"],REPEATS)
        self.assertEqual([v["factor"]for v in r["rows"]],[32,64,128])
        for v in r["rows"]:
            pairs=v["paired_runs"];self.assertEqual(len(pairs),5)
            self.assertEqual(pairs[0]["order"],["historical","phase_major"])
            self.assertEqual(pairs[1]["order"],["phase_major","historical"])
            old=statistics.median(p["historical"]["wall_seconds"]for p in pairs)
            new=statistics.median(p["phase_major"]["wall_seconds"]for p in pairs)
            self.assertAlmostEqual(v["wall_speedup"],old/new)
            self.assertEqual(v["minimum_speedup_met"],old/new>=ACCEPT_MIN_SPEEDUP)
            self.assertFalse(v["minimum_speedup_met"])
        self.assertFalse(r["real_time_qualified"])
        self.assertFalse(r["callback_deadline_tested"])
