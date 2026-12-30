"""Extended diagnostic retains the original stimulus and gate identity."""
from pathlib import Path
import shutil
import unittest

import numpy as np

from scripts import check_mna_ordered_series_tail as tail
from scripts import check_mna_ordered_series_holdout as holdout
from scripts import check_mna_ordered_series as study
from scripts import check_mna_series_variants as prior

ROOT=Path(__file__).resolve().parents[1]


class TailScope(unittest.TestCase):
    def test_exact_original_prefix_and_appended_silence(self):
        x=tail.stimulus()
        self.assertEqual(len(x),16384)
        np.testing.assert_array_equal(x[:4096],prior.stimulus())
        self.assertFalse(np.any(x[4096:]))


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class TailNative(unittest.TestCase):
    def test_weakly_damped_original_refusal_retained_for_diagnostic(self):
        case,order,guard=next(v for v in holdout.POPULATION if v[0].name=="weakly_damped")
        original=study.evaluate(case,order,guard)
        longer=study.evaluate(case,order,guard,values=tail.stimulus())
        self.assertEqual(original["status"],"incomplete")
        self.assertEqual(longer["status"],"passed")
        for label,p in original["probes"].items():
            self.assertEqual(p["forms"]["ordered"]["native_limit"],longer["probes"][label]["forms"]["ordered"]["native_limit"])
