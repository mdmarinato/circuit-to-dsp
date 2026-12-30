"""Unreduced reference and fixed nonimpulse gate checks."""
from pathlib import Path
import shutil
import unittest

import numpy as np

from scripts import check_mna_active_conservation as active
from scripts import check_mna_active_nonimpulse as nonimpulse
from scripts.check_mna_native_render import series_nonimpulse_stimulus

ROOT=Path(__file__).resolve().parents[1]
WIDE=np.finfo(np.longdouble).eps<np.finfo(float).eps


class UnreducedReferenceTests(unittest.TestCase):
    def test_nonfinite_refuses(self):
        model=active.build(active.POPULATION[0])
        with self.assertRaises(ValueError):
            nonimpulse.full_reference(model,[float("nan")])

    @unittest.skipUnless(WIDE,"Unreduced reference requires wider residual arithmetic")
    def test_all_six_full_reference_rows_and_original_input_constraint(self):
        u=series_nonimpulse_stimulus()
        for case in active.POPULATION:
            with self.subTest(case=case.name):
                model=active.build(case)
                trace,d=nonimpulse.full_reference(model,u)
                self.assertEqual(trace.shape,(len(u),len(model.G)))
                np.testing.assert_allclose(trace[:,model.node_map["in"]-1],u,atol=1e-14,rtol=0.)
                self.assertLessEqual(d["componentwise_backward_error"],d["limit"])

    @unittest.skipUnless(WIDE,"Unreduced reference requires wider residual arithmetic")
    def test_singular_reference_refuses(self):
        model=active.build(active.POPULATION[0])
        model.G[:]=0.;model.C[:]=0.
        with self.assertRaises(ValueError):
            nonimpulse.full_reference(model,[0.,1.])


@unittest.skipUnless(WIDE and (ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Wide residual arithmetic, pinned Vult, Node and C++ required")
class NonimpulseNativeTests(unittest.TestCase):
    def test_follower_holdout_reference_and_native(self):
        result=nonimpulse.evaluate(active.POPULATION[4])
        self.assertEqual(len(result["probes"]),9)
        self.assertTrue(all(p["ordinary_passed"] and p["js_passed"] for p in result["probes"].values()))
        self.assertTrue(all(p["native_passed"] for p in result["probes"].values()),result["status"])
