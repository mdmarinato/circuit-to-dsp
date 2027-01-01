"""Retain actual PWL comparisons and receiver ground-return boundary."""
import itertools
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc094_coupling_transient import ROOT, PRIOR, LOADS, SHUNTS, reference, stimulus


class BMC094CouplingTransientTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc094-coupling-transient-714.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "741cbe6db74889a6c262d83b75591ffddce9ef8bc2f3992d5462b978e51c036d")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual((r["passes"],r["frames_per_case"]),(12,19200))
        self.assertEqual({(x["load_ohm"],tuple(x["side_shunts_ohm"])) for x in r["rows"]},
                         set(itertools.product(LOADS,SHUNTS)))
        for row in r["rows"]:
            self.assertLessEqual(row["max_error_v"],r["limit_v"])
            self.assertTrue(all(t>0 for t in row["modal_time_constants_s"]))
        self.assertGreater(r["series_mutant_error_v"],.1)
        self.assertEqual(r["pure_differential_DC_conductance_rank"],1)
        self.assertFalse(r["pure_differential_DC_absolute_reference_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_matched_and_asymmetric_receiver(self):
        x=stimulus()[:32]
        _,matched=reference(2000.,(100000.,100000.),x)
        _,asymmetric=reference(2000.,(100000.,10000.),x)
        self.assertLess(max(abs(matched[:,0]+matched[:,1])),1e-12)
        self.assertGreater(max(abs(asymmetric[:,0]+asymmetric[:,1])),1e-6)
