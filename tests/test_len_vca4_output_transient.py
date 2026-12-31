"""Actual four-current forced output transient and wrong-normal control."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vca4_output_transient import ROOT,TL074_SHA,MASKS,RATE

class LenVCA4OutputTransientTests(TestCase):
    def test_simultaneous_current_transient_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-vca4-output-transient-496.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f885a8a42160a7fe29a1226db98e556b891818995e0f2189914d2ba99b1f12e8")
        r=json.loads(raw)
        self.assertEqual(r["model_sha256"],TL074_SHA)
        self.assertEqual(r["sample_rate_hz"],RATE)
        self.assertEqual(r["sample_lane_comparisons"],57600)
        self.assertEqual([v["ideal_normal_closed"] for v in r["rows"]],[list(m) for m in MASKS])
        self.assertTrue(all(v["all_channels_pass"] and v["opposite_mask_refused"] for v in r["rows"]))
        self.assertFalse(r["actual_SSI2164_gain_qualified"])
        self.assertFalse(r["actual_jack_contacts_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
