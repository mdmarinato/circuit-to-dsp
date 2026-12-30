"""A longer RC diagnostic cannot replace the frozen original qualification."""
from copy import deepcopy
from pathlib import Path
import shutil
import unittest

import numpy as np

from scripts.check_mna_native_render import series_nonimpulse_stimulus
from scripts.check_mna_ordered_rc_tail import (
    ORIGINAL_SAMPLES, DIAGNOSTIC_SAMPLES, POPULATION, evaluate, stimulus, verify_prefix,
)


class OrderedRCTailTests(unittest.TestCase):
    def test_frozen_cases_and_exact_zero_extension(self):
        self.assertEqual(tuple(case.name for case in POPULATION),
                         ("grounded", "grounded_asym", "mixed", "mixed_reverse"))
        values = stimulus()
        self.assertEqual(len(values), DIAGNOSTIC_SAMPLES)
        np.testing.assert_array_equal(values[:ORIGINAL_SAMPLES], series_nonimpulse_stimulus())
        self.assertTrue(np.all(values[ORIGINAL_SAMPLES:] == 0.))

    @unittest.skipUnless(np.finfo(np.longdouble).eps < np.finfo(float).eps
                         and (Path(__file__).resolve().parents[1]/"node_modules/.bin/vultc").is_file()
                         and shutil.which("node") and shutil.which("c++"),
                         "Wide reference, pinned Vult, Node and C++ required")
    def test_real_slow_case_prefixes_and_original_refusal(self):
        case = next(case for case in POPULATION if case.name == "grounded_asym")
        row = evaluate(case)
        self.assertEqual(row["status"], "measured")
        self.assertEqual(row["prefixes_verified"], 5)
        self.assertEqual(row["original"]["status"], "incomplete")
        self.assertEqual(row["original"]["samples"], ORIGINAL_SAMPLES)
        self.assertEqual(row["extended_diagnostic"]["samples"], DIAGNOSTIC_SAMPLES)
        changed = deepcopy(row["extended_diagnostic"])
        probe = next(iter(changed["probes"].values()))
        probe["diagnostic_prefix"]["native_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "trace prefix"):
            verify_prefix(row["original"], changed)
