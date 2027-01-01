"""Distinct non-musical raw test signals preserve exact sample bits and reset."""
from hashlib import sha256
import json
from unittest import TestCase
import numpy as np
from scripts.check_len_filter2_phase_major_raw import ROOT,FRAMES,PASSES,read

class Filter2PhaseMajorRawTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-filter2-phase-major-raw-607.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"dc3a82efe806f1f78704284a1f39e37ffd0399f8e84cbadb8c1a68659c043131")
        r=json.loads(raw)
        self.assertEqual(r["scalar_bit_comparisons"],98304)
        self.assertEqual([v["factor"]for v in r["rows"]],[32,64,128])
        self.assertTrue(all(v["reset_repeat_exact"]and v["absent_lane_exact"]for v in r["rows"]))
        self.assertFalse(r["real_time_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_reset_bytes_not_just_numerical_equality(self):
        v=np.zeros((PASSES,FRAMES,2),dtype=np.float64)
        self.assertEqual(read(v.tobytes()).shape,(PASSES,FRAMES,2))
        v[1,0,0]=-0.
        with self.assertRaises(ValueError):read(v.tobytes())
