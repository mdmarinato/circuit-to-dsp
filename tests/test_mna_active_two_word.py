"""Bounded two-word active state experiment, physical scalar limits retained."""
from dataclasses import replace
from pathlib import Path
import shutil
import unittest

from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
from circuit2vult.vultgen.linear_two_word import normalized_coefficient,pair_bounds,two_word_source
from scripts import check_mna_active_conservation as active

ROOT=Path(__file__).resolve().parents[1]


class TwoWordKernelTests(unittest.TestCase):
    def test_coefficient_normalization_exact_and_original_bounds(self):
        for c in (0.,1.,-.99999,1000.,-2000.,1e-30,1e6):
            m,s=normalized_coefficient(c)
            self.assertEqual(m*s,c)
            lo,hi=pair_bounds(c)
            self.assertLessEqual(lo,c)
            self.assertGreaterEqual(hi,c)
        for c in (1e-31,1e7,float("inf"),float("nan")):
            with self.subTest(c=c),self.assertRaises(ValueError):
                normalized_coefficient(c)

    def test_guard_and_scalar_contract(self):
        k=reduce_independent_storage(active.build(active.POPULATION[2]),"raw",equilibrate=True)
        source=two_word_source(k)
        self.assertIn("scalar output",source)
        self.assertIn("mem state0l",source)
        self.assertNotEqual(source,k.source())
        with self.assertRaises(ValueError):
            two_word_source(replace(k,transition=((1.1,0.),(0.,1.1))))
        with self.assertRaises(ValueError):
            two_word_source(replace(k,observe=(1e7,0.)))
        with self.assertRaises(ValueError):
            active.evaluate(active.POPULATION[0],two_word=True)


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class NativeTwoWordTests(unittest.TestCase):
    def test_finite_follower_holdout_physical_gate(self):
        case=active.POPULATION[4]
        ordinary=active.evaluate(case,equilibrate=True)
        candidate=active.evaluate(case,equilibrate=True,two_word=True)
        self.assertTrue(all(p["js_passed"] for p in candidate["probes"].values()))
        self.assertTrue(candidate["conservation"]["reference"]["passed"])
        self.assertTrue(candidate["conservation"]["js"]["passed"])
        for label,p in ordinary["probes"].items():
            v=candidate["probes"][label]
            self.assertEqual(v["native_waveform_limit"],p["native_waveform_limit"])
            if p["native_passed"]:
                self.assertTrue(v["native_passed"],label)

    def test_unrepresentable_raw_output_remains_refused(self):
        case=active.POPULATION[3]
        candidate=active.evaluate(case,equilibrate=True,two_word=True)
        for label in ("node:raw","voltage_branch:Eraw"):
            p=candidate["probes"][label]
            self.assertGreater(p["float32_output_floor"],p["native_waveform_limit"])
            self.assertFalse(p["native_passed"])
