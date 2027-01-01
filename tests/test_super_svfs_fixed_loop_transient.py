"""Independent analytic pulse reference, not physical loop stability."""
import json
from hashlib import sha256
from unittest import TestCase
import numpy as np
from scripts.check_super_svfs_fixed_loop_transient import ROOT,ideal,START

class SuperSVFsLoopTransientTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-svfs-fixed-loop-transient-623.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ce8a83eea1228b26ba431e2e7d1fdf47dcf66333ae52951e369820685ed21933")
        r=json.loads(raw);self.assertEqual((r["cases"],r["passes"]),(18,18))
        self.assertEqual({v["frames"]for v in r["rows"]},{4800})
        self.assertEqual(sum(v["lane"]=="translated_TL074"for v in r["rows"]),9)
        self.assertTrue(r["unstable_zero_RES_not_simulated"])
        self.assertFalse(r["actual_closed_loop_stability_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_causal_reference_and_guard(self):
        self.assertTrue(np.all(ideal(-20,.5,np.array([0.,START/2]))==0))
        with self.assertRaises(ValueError):ideal(-20,0,np.array([0.,START]))
