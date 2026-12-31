"""Two coupling capacitors per leg and explicit loading are retained."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc047_differential_boundary import ROOT,reference

class BMC047DifferentialBoundaryTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc047-differential-boundary-673.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"56b5b9da0dba27dc028cfc28befa59fa609aa6e59784b2553ebfa44ad9bd0736")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["passes"]),(384,384))
        self.assertEqual(r["series_pair_ideal_equivalent_F"],5e-6)
        self.assertGreater(r["single_cap_instead_of_series_pair_error"],.3)
        self.assertFalse(r["actual_polarized_cap_bias_ESR_leakage_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_common_to_differential_load_sensitivity(self):
        symmetric=reference((1.,1.),2000.,(100000.,100000.),20)
        unequal=reference((1.,1.),2000.,(100000.,10000.),20)
        self.assertAlmostEqual(abs(symmetric[2]-symmetric[3]),0.,places=12)
        self.assertGreater(abs(unequal[2]-unequal[3]),.05)
