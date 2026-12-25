import unittest

import numpy as np

from scripts.check_spicelite_uic import cases, summarize


class SpiceLiteInitialConditionTest(unittest.TestCase):
    def test_independent_expected_trace(self):
        t = np.linspace(0., .005, 1001)
        v = 5. * np.exp(-1000. * t)
        out = summarize(np.column_stack((t, v)), 5., 1e-6)
        self.assertAlmostEqual(out["voltage_at_1ms_v"], 5. / np.e, places=12)
        self.assertLess(out["energy_residual_j"], 2e-10)

    def test_stale_or_lost_state_and_wrong_capacitance_cannot_pass(self):
        t = np.linspace(0., .005, 1001)
        for v in (np.zeros_like(t), 5. * np.exp(-500. * t), 4. * np.exp(-1000. * t)):
            with self.subTest(first=v[0]), self.assertRaisesRegex(ValueError, "exponential"):
                summarize(np.column_stack((t, v)), 5., 1e-6)

    def test_nonidentical_deck_and_incomplete_trace_rejected(self):
        with self.assertRaisesRegex(ValueError, "exact pinned"):
            cases(b"other source")
        t = np.linspace(0., .0049, 981)
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            summarize(np.column_stack((t, 5. * np.exp(-1000. * t))), 5., 1e-6)
