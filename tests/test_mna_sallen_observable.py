"""Scalar observable candidate and product scope boundaries."""
from pathlib import Path
import shutil
import unittest

from circuit2dsp.second_order import experimental_sallen_key_delta_source,second_order_model
from scripts import check_mna_sallen_observable as audit
from scripts.check_mna_sallen_key import STRATA,checked_model,deck

ROOT=Path(__file__).resolve().parents[1]


class ScopeTests(unittest.TestCase):
    def test_default_source_is_not_the_observable_candidate(self):
        graph,_=checked_model(deck(STRATA[2]))
        default=second_order_model(graph)[2]
        candidate=experimental_sallen_key_delta_source(graph)
        self.assertIn("mem state_1;",default)
        self.assertNotIn("mem c_v;",default)
        self.assertIn("mem c_v;",candidate)
        self.assertNotEqual(default,candidate)

    def test_wrong_feedback_rejected(self):
        from circuit2dsp.kicad_spice import read_uploaded_netlist
        graph=read_uploaded_netlist(deck(STRATA[0],broken=True))
        with self.assertRaisesRegex(ValueError,"unity-gain follower"):
            experimental_sallen_key_delta_source(graph)


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file()
                     and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class NativeTests(unittest.TestCase):
    def test_slow_candidate_qualified_but_default_not_equivalent(self):
        row=audit.evaluate(STRATA[2])
        self.assertTrue(row["independent_passed"],row)
        self.assertFalse(row["original_equivalence_passed"],row)
        self.assertLessEqual(row["metrics"]["js_vs_compensated_mna_v"],1e-10)
        self.assertLessEqual(row["metrics"]["native_vs_js_v"],1e-7)

    def test_high_corner_and_reverse_candidate(self):
        for case,reverse in ((STRATA[-1],False),(STRATA[0],True)):
            with self.subTest(case=case.name,reverse=reverse):
                row=audit.evaluate(case,reverse=reverse)
                self.assertTrue(row["independent_passed"],row)
                self.assertTrue(row["original_equivalence_passed"],row)
