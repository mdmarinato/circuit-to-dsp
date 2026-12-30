"""Split observation is a diagnostic, never an alternate audio output."""
from pathlib import Path
import shutil
import unittest

import numpy as np

from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
from circuit2vult.vultgen.linear_two_word import two_word_source
from scripts import check_mna_active_conservation as active
from scripts.check_mna_active_split_observation import TARGETS, observation_sources, inputs, evaluate, metrics


class ActiveSplitObservationTests(unittest.TestCase):
    def test_scalar_source_and_fixed_population_unchanged(self):
        self.assertEqual(len(TARGETS),7)
        self.assertEqual(sum(not row[3] for row in TARGETS),5)
        self.assertEqual(sum(not row[4] for row in TARGETS),3)
        kernel=reduce_independent_storage(active.build(active.POPULATION[2]),"raw",probe="node",equilibrate=True)
        sources=observation_sources(kernel)
        self.assertEqual(sources["scalar"],two_word_source(kernel,ordered=True))
        self.assertEqual(sources["high"].replace("  return a5_r_s;\n","  return a5_r_s + a5_r_e;\n"),
                         sources["scalar"])
        self.assertEqual(sources["low"].replace("  return a5_r_e;\n","  return a5_r_s + a5_r_e;\n"),
                         sources["scalar"])

    def test_exact_scalar_roundtrip_does_not_establish_pair_accuracy(self):
        js=np.array([16.0000005,0.])
        scalar=js.astype(np.float32).astype(float)
        result=metrics(js,scalar,scalar,np.zeros_like(js),js,current=False)
        self.assertTrue(result["roundtrip_exact"])
        self.assertFalse(result["scalar_passed"])
        self.assertFalse(result["pair_passed"])

    @unittest.skipUnless(np.finfo(np.longdouble).eps < np.finfo(float).eps
                         and (Path(__file__).resolve().parents[1]/"node_modules/.bin/vultc").is_file()
                         and shutil.which("node") and shutil.which("c++"),
                         "Wide reference, pinned Vult, Node and C++ required")
    def test_real_scalar_floor_is_not_promoted_by_pair_diagnostic(self):
        case=active.POPULATION[2]
        row=evaluate(case,"raw","node",False,"nonimpulse",inputs()["nonimpulse"])
        self.assertTrue(row["scalar_classification_matched"])
        self.assertFalse(row["scalar_passed"])
        self.assertGreater(row["float32_floor"]["peak_abs"],row["native_limit"])
        self.assertTrue(row["roundtrip_exact"],row["scalar_roundtrip"])
        self.assertTrue(row["pair_passed"],row)
        self.assertTrue(row["low_sign_detected"],row)
