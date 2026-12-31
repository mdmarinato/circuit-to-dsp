"""Pinned actual host code to isolated output waveform chain diagnostic."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_code_to_output import ROOT,PRIOR_SHA,TL072_SHA,DT,RAMP,LIMIT

class LenEnvelope2CodeToOutputTests(TestCase):
    def test_actual_bridge_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-code-to-output-464.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"4a39d8d3d4f2334c4438c61953825ec95401957c9aec750ceb27b0a8daa5fcbf")
        r=json.loads(raw)
        self.assertEqual(r["prior_SPI_sha256"],PRIOR_SHA)
        self.assertEqual(r["model_sha256"],TL072_SHA)
        self.assertEqual(r["conditional_tick_s"],DT)
        self.assertEqual(r["authored_ramp_s"],RAMP)
        self.assertEqual(len(r["rows"]),24)
        self.assertEqual(r["output_comparisons"],1008)
        for v in r["rows"]:
            self.assertTrue(v["pass"])
            self.assertLessEqual(v["output_max_ideal_error_v"],LIMIT)
            self.assertLessEqual(v["input_max_error_v"],1e-8)
            self.assertEqual(v["DAC_channel"],"BA"[v["lane"]])
        for k in ("actual_DAC_timing_qualified","actual_AVR_timing_qualified","installed_parts_verified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[k])
