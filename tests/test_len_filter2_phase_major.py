"""Phase-major table changes layout, not operation order or measured trace."""
from hashlib import sha256
import json
from unittest import TestCase
import numpy as np
from scripts.check_len_filter2_phase_major import ROOT,phase_table,optimized_header
from scripts.check_len_filter2_high_rate_resampler import FACTORS,taps

class Filter2PhaseMajorTest(TestCase):
    def test_phase_table_no_reordered_coefficients(self):
        for factor in FACTORS:
            h=taps(factor);table=phase_table(factor)
            self.assertEqual(table.shape,(factor,65))
            for p in range(factor):
                n=len(h[p::factor])
                self.assertEqual(table[p,:n].tobytes(),(factor*h[p::factor]).tobytes())
                self.assertTrue(np.all(table[p,n:]==0))
            text=optimized_header(factor)
            self.assertIn("q<64+(p==0)",text)
            self.assertNotIn("L*taps[k]*xhist",text)
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-phase-major-606.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7189c43a125be706d66f80b32486e18f6d4b96470e02187ea300fd2db1ee1f94")
        r=json.loads(raw)
        self.assertEqual([v["factor"]for v in r["rows"]],[32,64,128])
        self.assertTrue(all(v["repeat_exact"]for v in r["rows"]))
        self.assertTrue(r["core_signal_and_historical_wire_observations_exact"])
        self.assertFalse(r["real_time_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
