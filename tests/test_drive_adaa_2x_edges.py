"""Reject invalid numeric traces even if both partitions return the same bytes."""
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from scripts import check_drive_adaa_2x_edges as bench


class EdgeReceiptTests(TestCase):
    def test_same_nan_in_both_partitions_cannot_pass(self):
        real = bench.render
        calls = []

        def broken(*args):
            result = real(*args)
            result[1080] = np.nan
            calls.append(result.copy())
            return result

        with patch.object(bench, "render", broken):
            with self.assertRaisesRegex(ValueError, "C99 output.*finite"):
                bench.check()
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0].tobytes(), calls[1].tobytes())

    def test_trace_shape_and_finiteness(self):
        good = np.zeros(len(bench.X))
        bad = good.copy()
        bad[1080] = np.inf
        for trace in (good[:-1], good[:, None], bad):
            with self.assertRaisesRegex(ValueError, "finite one-dimensional"):
                bench.require_trace("Reference", trace)
