"""Require the complete grid and both independent tolerances."""

import unittest

from scripts.check_ca72_tracking import GRID, passed


class TrackingTests(unittest.TestCase):
    def setUp(self):
        self.rows = [{"range": name, "key": key, "error_cents": 0.,
                      "current_relative_error": 0.} for name, key in sorted(GRID)]

    def test_duplicate_cannot_replace_missing_point(self):
        self.assertEqual(len(self.rows), 90)
        self.assertTrue(passed(self.rows))
        self.assertFalse(passed(self.rows[:-1] + self.rows[:1]))

    def test_single_outlier_rejects_grid(self):
        for field, value in (("error_cents", -1.01), ("current_relative_error", .0011),
                             ("current_relative_error", float("nan"))):
            with self.subTest(field=field, value=value):
                self.assertFalse(passed([dict(self.rows[0], **{field: value}), *self.rows[1:]]))
