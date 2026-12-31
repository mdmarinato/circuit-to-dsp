"""Actual same-kernel isolated HP tone diagnostic, not a corrected profile."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_filter2_high_rate_hp_isolation import ROOT,DIRECT_SHA,CAUSAL_SHA
from scripts.check_len_filter2_output_fit import LIMITS


class Filter2HighRateHPIsolationTests(TestCase):
    def test_actual_single_tone_pass_retains_multitone_refusal(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-high-rate-hp-isolation-434.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "5749e40855a50ba0171e501471c28b58aae9fb7a0efe250fc1dbf5b8fb6599ab")
        r=json.loads(raw)
        self.assertEqual(r["prior_direct_sha256"],DIRECT_SHA)
        self.assertEqual(r["prior_causal_sha256"],CAUSAL_SHA)
        self.assertTrue(r["original_simultaneous_refusal_retained"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
        self.assertEqual([v["path"] for v in r["rows"]],["direct","causal"])
        for row in r["rows"]:
            self.assertTrue(row["absent_channel_peak_zero"])
            for k in ("absolute","wire_relative"):
                if k in row:
                    self.assertTrue(row[k]["pass"])
                    self.assertLessEqual(row[k]["db"],LIMITS[0])
                    self.assertLessEqual(row[k]["deg"],LIMITS[1])
        old=json.loads((ROOT/"database/source-revision-audits/len-filter2-high-rate-causal-holdout-431.json").read_bytes())
        failure=next(v for v in old["result"]["observations"] if
                     (v["mode"],v["driver"],v["output"],v["hz"])==("hp",1,1,40))
        self.assertFalse(failure["absolute"]["pass"])
        self.assertFalse(failure["wire_relative"]["pass"])
