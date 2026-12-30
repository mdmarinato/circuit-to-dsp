"""Compensated delta-state source remains separately qualified."""
from pathlib import Path
import shutil
import unittest

import numpy as np

from circuit2vult.vultgen.linear_kernel import _guard_delta_target
from scripts import check_mna_sallen_compensated as audit
from scripts import check_mna_second_order_precision as precision

ROOT=Path(__file__).resolve().parents[1]


class DeltaScopeTests(unittest.TestCase):
    def test_effective_delta_matrix_must_be_stable(self):
        _guard_delta_target(np.diag([-.1,-.2]))
        for value in (0.,.01,-2.):
            with self.subTest(value=value), self.assertRaises(ValueError):
                _guard_delta_target(np.diag([value,-.2]))

    def test_decimal_emulation_detects_rounded_literal_contribution(self):
        literals=(.123456789123,.2,.3,.4,-.1)
        signal=np.array([.125,0.,.0625,0.])
        decimal=precision.emulate(literals,signal,native_arithmetic=False,literal_float32=False)
        binary=precision.emulate(literals,signal,native_arithmetic=False)
        self.assertGreater(np.max(abs(decimal-binary)),0.)
        with self.assertRaises(ValueError):
            precision.emulate(literals,signal,native_arithmetic=True,literal_float32=False)


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file()
                     and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class CompensatedQualificationTests(unittest.TestCase):
    def test_low_corner_independent_candidate_but_not_equivalent_to_product(self):
        row=audit.evaluate(audit.STRATA[2])
        self.assertTrue(row["independent_candidate_passed"],row)
        self.assertFalse(row["original_js_equivalence_passed"],row)
        m=row["metrics"]
        self.assertLess(m["compensated_native_vs_js_v"],m["standard_native_vs_js_v"])
        self.assertLessEqual(m["compensated_native_vs_js_v"],1e-7)
        self.assertLessEqual(m["emitted_decimal_js_vs_product_v"],1e-10)
        self.assertGreater(m["product_js_vs_analytic_v"],1e-10)
        self.assertEqual(set(row["probes"]),{"node:a","node:b","node:out","capacitor:c1","capacitor:c2"})
        self.assertTrue(all(p["passed"] for p in row["probes"].values()))

    def test_reversed_and_high_corner_probes_and_decimal_order(self):
        for case,reverse in ((audit.STRATA[0],True),(audit.STRATA[-1],False)):
            with self.subTest(case=case.name,reverse=reverse):
                row=audit.evaluate(case,reverse=reverse)
                self.assertTrue(row["independent_candidate_passed"],row)
                self.assertTrue(row["original_js_equivalence_passed"],row)
                self.assertEqual(row["feedback_first"],case.name=="high_corner")
                self.assertLessEqual(row["metrics"]["emitted_decimal_js_vs_product_v"],1e-10)
