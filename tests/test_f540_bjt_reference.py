"""Guard the F540 diagnostic without redistributing the original data."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from scripts.check_f540_bjt_reference import CURVES, held_out_line, load


class F540BjtReferenceTest(unittest.TestCase):
    def test_holdout_cannot_leak_into_apparent_early_fit(self):
        v = np.arange(1., 14.)
        i = 1e-3 + 1e-5 * v
        a = held_out_line(v, i)
        i[2::2] += 2e-3
        b = held_out_line(v, i)
        self.assertAlmostEqual(a["apparent_early_v"], 100.)
        self.assertEqual(a["apparent_early_v"], b["apparent_early_v"])
        self.assertLess(a["peak_holdout_linear_a"], 1e-14)
        self.assertAlmostEqual(b["peak_holdout_linear_a"], 2e-3)

    def test_modified_source_refused(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / CURVES[0]).write_text("not the pinned capture\n")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                load(root, CURVES, (35, 5))
