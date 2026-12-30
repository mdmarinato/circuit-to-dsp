"""Check prospective split, unchanged ordinary source and high-frequency falsifier."""
from pathlib import Path
import shutil
import unittest

from circuit2dsp.kicad_spice import read_uploaded_netlist
from circuit2dsp.second_order import (experimental_sallen_key_signed_delta_source,
                                      experimental_sallen_key_delta_source,second_order_model,
                                      SecondOrderPrecisionError)
from scripts import check_sallen_signed_migration as signed
from scripts import check_sallen_product_migration as migration
from scripts.check_mna_sallen_key import STRATA,Stratum,deck

ROOT=Path(__file__).resolve().parents[1]


class SignedScopeTests(unittest.TestCase):
    def test_prospective_holdout_keeps_all_previous_value_order_pairs(self):
        self.assertEqual(signed.POPULATION[:18],migration.POPULATION)
        self.assertEqual(len(signed.HOLDOUT_POPULATION),10)
        self.assertEqual(len({deck(case,reverse=rev) for case,rev in signed.POPULATION}),28)

    def test_mathematical_boundary_and_default_source(self):
        for i in (0,1,2,3):
            case=signed.HOLDOUT[i]
            graph=read_uploaded_netlist(deck(case))
            source=experimental_sallen_key_signed_delta_source(graph)
            standard=second_order_model(graph)[2]
            self.assertIn("mem state_1;",standard)
            self.assertNotEqual(standard,source)
            if i in (0,2):
                self.assertIn("alternating complementary",source)
                self.assertIn("inc_w + c_w",source)
            else:
                self.assertEqual(source,experimental_sallen_key_delta_source(graph))

    def test_old_stability_guard_is_still_mandatory(self):
        # Very fast analog corner drives both digital poles close to -1.
        case=Stratum("too_fast",1.,1.,1e-12,1e-12,("1","1","1p","1p"))
        graph=read_uploaded_netlist(deck(case))
        with self.assertRaises(SecondOrderPrecisionError):
            experimental_sallen_key_signed_delta_source(graph)
        wrong=read_uploaded_netlist(deck(STRATA[0],broken=True))
        with self.assertRaisesRegex(ValueError,"unity-gain follower"):
            experimental_sallen_key_signed_delta_source(wrong)


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file()
                     and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class SignedNativeTests(unittest.TestCase):
    def test_prior_high_corner_falsifier_under_same_limits(self):
        previous=migration.evaluate(migration.NOVEL[8])
        result=signed.evaluate(migration.NOVEL[8])
        self.assertFalse(previous["candidate_passed"],previous)
        self.assertTrue(result["candidate_passed"],result)
        self.assertLessEqual(result["metrics"]["candidate_native_vs_js_v"],1e-7)
        self.assertEqual(result["input_sha256"],previous["input_sha256"])
        self.assertTrue(result["candidate_wrapper"]["wrapper_passed"])

    def test_held_out_high_q_failure_remains_blocked(self):
        result=signed.evaluate(signed.HOLDOUT[2])
        self.assertEqual(result["partition"],"holdout")
        self.assertEqual(result["baseline"]["status"],"passed")
        self.assertFalse(result["candidate_passed"],result)
        self.assertGreater(result["metrics"]["candidate_native_vs_js_v"],1e-7)

    def test_new_boundary_below_and_above(self):
        for case in signed.HOLDOUT[:2]:
            with self.subTest(case=case.name):
                result=signed.evaluate(case)
                self.assertTrue(result["candidate_passed"],result)
                self.assertEqual(result["partition"],"holdout")
