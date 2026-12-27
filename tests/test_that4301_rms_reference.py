"""Keep the manufacturer bench exact and reject ambiguous measurements."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from scripts.check_that4301_rms_reference import mean_window, pinned_model, simulate, transition


class That4301RmsReferenceTest(unittest.TestCase):
    def test_refuse_unpinned_zip_or_device_before_entering_spice(self):
        with TemporaryDirectory() as folder:
            original = Path(folder) / "other.zip"
            original.write_bytes(b"PK\003\004")
            with self.assertRaisesRegex(ValueError, "exact pinned"):
                pinned_model(original)
        with self.assertRaisesRegex(ValueError, "macro digest"):
            simulate(b"not the official model", 10, 8e-6)

    def test_midpoint_interpolates_between_cycle_means(self):
        t = np.array([.0005, .0015, .0025, .0035])
        v = np.array([3., 2.8, 2.1, 0.])
        self.assertAlmostEqual(transition(t, v, .001, .004, 3., 1.), .001547619047619)

    def test_missing_or_recrossed_midpoint_is_not_a_result(self):
        t = np.arange(5) / 1000
        for values in ([5., 5., 5., 5., 5.], [5., 1., 4., 1., 0.]):
            with self.subTest(values=values), self.assertRaisesRegex(ValueError, "exactly one"):
                transition(t, np.array(values), 0, .005, 5, 1)
        with self.assertRaisesRegex(ValueError, "trace window"):
            mean_window(t, np.full(5, float("nan")), 0, .005)
