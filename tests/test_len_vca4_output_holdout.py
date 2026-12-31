"""Fresh isolated output holdouts preserve the original diagnostic limits."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vca4_output_holdout import ROOT,PRIOR_SHA,LOADS,FREQS

class LenVCA4OutputHoldoutTests(TestCase):
    def test_fresh_actual_load_and_frequency_observations(self):
        raw=(ROOT/"database/source-revision-audits/len-vca4-output-holdout-495.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5b38e5c8cfcf46c42dcca4210f06a84444684e51e490d02c70cfc6833aa22652")
        d=json.loads(raw)
        self.assertEqual(d["prior_sha256"],PRIOR_SHA)
        self.assertEqual(d["loads_ohm"],list(LOADS))
        self.assertEqual(d["frequencies_hz"],list(FREQS))
        self.assertEqual(len(d["rows"]),1536)
        self.assertEqual(sum(v["pass"] for v in d["rows"]),1466)
        for load in LOADS:
            r=[v for v in d["rows"] if v["patched_load_ohm"]==load]
            self.assertEqual(sum(v["zero_target"] and not v["pass"] for v in r),12)
            self.assertEqual(sum(not v["zero_target"] and not v["pass"] for v in r),23)
        self.assertTrue(d["prior_refusals_preserved"])
        self.assertFalse(d["actual_SSI2164_gain_qualified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
