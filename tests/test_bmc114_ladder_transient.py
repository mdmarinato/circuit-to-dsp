"""Conditional dynamic source ladder and preserved threshold refusals."""
import json
from unittest import TestCase
import numpy as np
from scripts.check_bmc114_ladder_transient import ROOT,RATE,FRAMES,stimulus,wanted,band
class BMC114LadderTransientTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc114-ladder-transient-1051.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["rate_hz"],r["frames_per_case"]),(8,8,RATE,FRAMES))
        self.assertTrue(all(0<q["unordered_samples"]<FRAMES and q["max_error_v"]<=r["limit_v"]for q in r["rows"]))
        self.assertFalse(r["actual_1N60P_dynamic_junction_and_TL074_output_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_imposed_band_state(self):
        self.assertAlmostEqual(band(0.,-1.,1.,.2,20.),0.)
        self.assertGreater(band(0.,2.,1.,.2,20.),1.)
        a=stimulus(1.)
        self.assertEqual((len(a),a[0],a[-1]),(FRAMES,0.,0.))
        self.assertTrue(np.isfinite(wanted(1.,a[:32],.2,20.)).all())
