"""Test all original normal-chain assumptions without nonlinear promotion."""
import itertools
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc103_normal_chain import ROOT, PRIOR, SOURCE_R, groups, reference


class BMC103NormalChainTest(TestCase):
    def test_exact_receipt(self):
        raw = (ROOT / "database/source-revision-audits/bmc103-normal-chain-700.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "4a62999ba526ccb13b8068c32960ec872bfb9c89ea650e6108352be5c78b4c59")
        r = json.loads(raw)
        self.assertEqual(r["prior_sha256"], PRIOR)
        self.assertEqual(r["passes"], 32)
        self.assertEqual({(tuple(x["mask"]), x["source_resistance_ohm"]) for x in r["rows"]},
                         set(itertools.product(itertools.product((False, True), repeat=4), SOURCE_R)))
        for row in r["rows"]:
            target = reference(row["mask"], row["source_resistance_ohm"])
            self.assertEqual(row["expected"], target)
            self.assertLessEqual(max(abs(a - b) for a, b in zip(row["actual"], target)),
                                 r["tolerance_v"])
        self.assertGreater(r["always_first_mutant_error_v"], .01)
        self.assertTrue(r["diodes_forced_open"])
        self.assertFalse(r["nonlinear_devices_qualified"])
        self.assertFalse(r["physical_jacks_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_successive_contact_semantics(self):
        self.assertEqual(groups((False, True, False, True)), [-1, 1, 1, 3])
        self.assertEqual(reference((False,) * 4, 1000), [0.] * 8)
        self.assertEqual(groups((True, True, False, False)), [0, 1, 1, 1])
