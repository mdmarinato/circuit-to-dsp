"""Verify independent routes, scope guard and actual compiled replay."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_ideal_trimmed_balanced_runtime import ROOT, PRIOR, TRIMS, source, measure, fixtures, render


class IdealTrimmedBalancedRuntimeTest(TestCase):
    def test_receipt_and_compiled_replay(self):
        raw=(ROOT/"database/source-revision-audits/ideal-trimmed-balanced-runtime-719.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "7d596140f98f9b6d84c598335f716b34d014e873dc4c49c49a4dea930a4c9cc7")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual((r["passes"],r["scalar_comparisons_per_host"]),(2,262144))
        for trim,row in zip(TRIMS,r["rows"]):
            self.assertEqual(row["source_sha256"],sha256(source(trim).encode()).hexdigest())
            self.assertTrue(row["antiphase_exact"] and row["single_lane_isolation_exact"])
        self.assertFalse(r["actual_eight_channel_package_and_supply_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        current=measure()
        self.assertEqual(current["passes"],2)
        self.assertEqual([r["source_sha256"]for r in current["rows"]],
                         [r["source_sha256"]for r in r["rows"]])

    def test_invalid_parameters(self):
        with self.assertRaises(ValueError):source(20000.)
        x=fixtures();x[0,0]=.001
        with self.assertRaises(ValueError):render(source(50000.),x)
        x=fixtures();x[1,0]=.11
        with self.assertRaises(ValueError):render(source(50000.),x)
