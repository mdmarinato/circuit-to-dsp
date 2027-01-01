"""Conditional joined waveform: preserve per-sample refusal counts."""
import json
from unittest import TestCase
import numpy as np
from scripts.check_bmc114_joined_transient import ROOT,ref,stimulus,FRAMES,RATE,PROBES
class BMC114JoinedTransientTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc114-joined-transient-1054.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["rate_hz"],r["frames_per_case"]),(8,8,RATE,FRAMES))
        self.assertTrue(all(q["max_error_v"]<=r["limit_v"]and q["unordered_samples"]>0 for q in r["rows"]))
        for q in r["rows"]:
            if q["electrical_fractions_from_pin1"]==[.5]*5:
                self.assertEqual((q["mixer_rail_refusal_samples"],q["output_boundary_refusal_samples"]),(0,0))
        self.assertEqual(sum(q["mixer_rail_refusal_samples"]for q in r["rows"]),1447)
        self.assertEqual(sum(q["output_boundary_refusal_samples"]for q in r["rows"]),3506)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_centered_short_trace(self):
        a=ref(1.,stimulus(1.)[:32],(.5,)*5,100000.)
        self.assertEqual(a.shape,(32,len(PROBES)))
        self.assertLess(np.max(abs(a[:,-1])),1e-10)
