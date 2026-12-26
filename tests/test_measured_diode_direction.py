"""Test held-out ordering and integrity without bundling third-party data."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from scripts.check_measured_diode_direction import forward, read


class MeasuredDiodeDirectionTest(unittest.TestCase):
    def test_alternating_holdout_does_not_refit_a_changed_point(self):
        current = np.geomspace(55e-6, .0048, 45)
        voltage = .031 * np.log1p(current / 120e-9) + 2.2 * current
        rows = {line: (v, i) for line, (v, i) in enumerate(zip(voltage, current, strict=True), 2)}
        baseline = forward(rows)
        self.assertTrue(baseline["passed"])
        self.assertLess(baseline["peak_error_v"], 1e-9)
        line = 3 + 2 * 10
        v, i = rows[line]
        changed = rows.copy()
        changed[line] = (v + .035, i)
        holdout = forward(changed)
        self.assertFalse(holdout["passed"])
        self.assertEqual(holdout["worst_line"], line)
        self.assertAlmostEqual(holdout["peak_error_v"], .035, places=8)
        for key in ("a_v", "is_a", "rs_ohm", "training_count"):
            self.assertEqual(baseline[key], holdout[key])

    def test_changed_bytes_are_rejected_before_any_fit(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "sb560_forward.csv"
            source.write_text("v_set,v_meas,i_meas\n0.2,0.19,0.001\n")
            with self.assertRaisesRegex(ValueError, "Incorrect pinned measurement bytes"):
                read(source.parent, source.name)
