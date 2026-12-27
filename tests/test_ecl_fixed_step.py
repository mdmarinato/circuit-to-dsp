import unittest

import numpy as np

from scripts.check_ecl_fixed_step import (ALPHA, SAVED_I, SAVED_V, advance, compare, device_current,
                                         emitter_voltage)


class ECLFixedStepTest(unittest.TestCase):
    def test_algebraic_emitter_closes_tail_kcl(self):
        for tank in (-.6, 0., SAVED_V, .6):
            emitter = emitter_voltage(tank)
            residual = ((emitter + 5.2) / 4700 + device_current(tank) + device_current(-tank)
                        - ALPHA * (device_current(tank - emitter) + device_current(-emitter)))
            self.assertLess(abs(residual), 1e-13)

    def test_step_is_repeatable_and_blocks_compose(self):
        def run(state, count):
            for _ in range(count):
                state = advance(*state, 1 / 48000)
            return state

        original = SAVED_V, SAVED_I
        self.assertEqual(run(original, 640), run(run(original, 113), 527))
        self.assertNotEqual(advance(*original, 1 / 48000), advance(*original, 1 / 48000, method="euler"))

    def test_compare_rejects_shifted_grid_and_missing_ordinal_edge(self):
        frames = np.arange(1, 4801)
        t = frames / 48000
        original = np.zeros((len(t), 3))
        original[:, 0] = (frames % 100 >= 50) * .6
        self.assertTrue(compare(t, original, original, 48000)["passed"])
        with self.assertRaisesRegex(ValueError, "Invalid"):
            compare(t + .0001, original, original, 48000)
        altered = original.copy()
        altered[49:99] = 0
        self.assertFalse(compare(t, altered, original, 48000)["passed"])
