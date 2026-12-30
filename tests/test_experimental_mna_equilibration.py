"""Opt-in physical-unit scaling with original-equation residual and controls."""
from pathlib import Path
import shutil
import unittest

import numpy as np

from circuit2vult.vultgen.linear_kernel import _equilibrated_algebraic_solve,reduce_independent_storage
from scripts import check_mna_active_conservation as active

ROOT=Path(__file__).resolve().parents[1]


class EquilibrationTests(unittest.TestCase):
    def test_power_of_two_scaling_recovers_distinct_units(self):
        A=np.array([[1e-9,0.],[0.,1e3]])
        rhs=np.array([[1e-9,2e-9],[3e3,4e3]])
        x,d=_equilibrated_algebraic_solve(A,rhs)
        np.testing.assert_allclose(x,[[1.,2.],[3.,4.]],atol=1e-14,rtol=1e-14)
        self.assertGreater(d["raw_condition"],1e10)
        self.assertLess(d["scaled_condition"],10.)
        self.assertLessEqual(d["componentwise_backward_error"],d["backward_error_limit"])

    def test_singular_near_singular_zero_and_extreme_scales_refuse(self):
        for A in (np.array([[1.,1.],[1.,1.]]),np.array([[1.,1.],[1.,1.+1e-14]]),
                  np.array([[1.,0.],[0.,0.]]),np.diag([1e-20,1.])):
            with self.subTest(matrix=A),self.assertRaises(ValueError):
                _equilibrated_algebraic_solve(A,np.ones((2,1)))

    def test_holdout_default_guard_unchanged_and_opt_in_scaled_only(self):
        model=active.build(active.POPULATION[-1])
        with self.assertRaisesRegex(ValueError,"ill-conditioned"):
            reduce_independent_storage(model,"out")
        evidence={}
        k=reduce_independent_storage(model,"out",equilibrate=True,diagnostics=evidence)
        self.assertGreater(evidence["raw_condition"],1e10)
        self.assertLess(evidence["scaled_condition"],10.)
        self.assertLessEqual(evidence["componentwise_backward_error"],evidence["backward_error_limit"])
        self.assertTrue(np.all(np.abs(np.linalg.eigvals(k.transition))<1.))

    def test_equilibrated_known_case_preserves_transfer(self):
        m=active.build(active.POPULATION[3])
        for node in ("out","raw","filt"):
            ordinary=reduce_independent_storage(m,node)
            scaled=reduce_independent_storage(m,node,equilibrate=True)
            np.testing.assert_allclose(scaled.transition,ordinary.transition,atol=1e-13,rtol=1e-12)
            np.testing.assert_allclose(scaled.observe,ordinary.observe,atol=1e-13,rtol=1e-12)


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class RealEquilibratedTests(unittest.TestCase):
    def test_blocked_holdout_compiled_and_independent_reference(self):
        row=active.evaluate(active.POPULATION[-1],equilibrate=True)
        self.assertTrue(all(p["js_passed"] for p in row["probes"].values()),row["conservation"])
        self.assertTrue(row["conservation"]["reference"]["passed"],row["conservation"])
        self.assertTrue(row["conservation"]["js"]["passed"],row["conservation"])
        self.assertEqual(row["status"],"incomplete")  # native limits retained
