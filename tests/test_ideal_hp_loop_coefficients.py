"""Pin exact compiled source coefficients without requiring bitwise BLAS parity."""
import json
from hashlib import sha256
from unittest import TestCase
import numpy as np
from scripts.check_ideal_hp_loop_runtime import ROOT,COEFFICIENT_PATH,COEFFICIENT_SHA,source,source_coefficients,coefficients


class IdealHPLoopCoefficientsTests(TestCase):
    def test_exact_archive_and_independent_coefficients(self):
        raw=COEFFICIENT_PATH.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),COEFFICIENT_SHA)
        d=json.loads(raw)
        original={}
        for name in ("ideal-hp-loop-runtime-782.json","ideal-hp-loop-holdout-783.json"):
            prior=(ROOT/"database/source-revision-audits"/name).read_bytes()
            for row in json.loads(prior)["rows"]:
                original[(row["imposed_incremental_resistance_ohm"],row["resonance_fraction"])]=(row["source_sha256"],sha256(prior).hexdigest())
        self.assertEqual(len(d["profiles"]),14)
        self.assertEqual(len(original),14)
        for row in d["profiles"]:
            key=(row["r_ohm"],row["resonance_fraction"])
            self.assertEqual((row["source_sha256"],row["prior_receipt_sha256"]),original[key])
            self.assertEqual(sha256(source(*key).encode()).hexdigest(),row["source_sha256"])
            # Recalculate independently from the state matrix; accept tiny
            # platform-level arithmetic differences, not a source identity change.
            for a,b in zip(source_coefficients(*key),coefficients(*key)):
                np.testing.assert_allclose(a,b,rtol=1e-12,atol=1e-13)
