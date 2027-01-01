"""Offline exact FOH scope stays distinct from physical and native verification."""
import json
from hashlib import sha256
from unittest import TestCase
import numpy as np
from scripts.check_bmc086_linear_loop_transient import ROOT,PRIOR,GRAPH,RATE,FRAMES,FRACTIONS,reference


class BMC086LinearLoopTransientTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc086-linear-loop-transient-781.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b08ea6321d97aba4e90978591cbbaf660c62b5505c4b865758c0b051960240f9")
        r=json.loads(raw)
        self.assertEqual((r["prior_pole_receipt_sha256"],r["prior_graph_receipt_sha256"]),(PRIOR,GRAPH))
        self.assertEqual((r["rate_hz"],r["frames_per_case"],r["passes"]),(RATE,FRAMES,9))
        self.assertEqual(r["prior_refused_bias_conditions_retained"],50)
        self.assertEqual(len(r["rows"]),3*len(FRACTIONS))
        self.assertTrue(all(row["max_error_v"]<=r["limit_v"]for row in r["rows"]))
        self.assertGreater(r["wrong_pickoff_mutant_error_v"],.014)
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_zero_and_shape(self):
        self.assertTrue(np.array_equal(reference(1000.,1.,np.zeros(32)),np.zeros((32,4))))
