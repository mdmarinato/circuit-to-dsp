"""Exercise edge pairing, missing transitions, and the startup-condition control."""

import math
import unittest

from scripts.check_bipolar_relaxation_reference import ORIGINAL, SAVED_TIMING
from scripts.check_circuitjs_bipolar_phase import compare_phase
from scripts.check_circuitjs_relaxation_engine import Sample


class CircuitJSBipolarPhaseTest(unittest.TestCase):
    step = 1e-5

    def fixture(self, delay=0.0, partial=False):
        # Synthetic logic states for the comparator, not the CircuitJS solver.
        first = ORIGINAL.first_rise(SAVED_TIMING) + delay
        for i in range(1, 12_001):
            t = i * self.step
            high = t >= first and math.fmod(t - first, ORIGINAL.period) < ORIGINAL.period / 2
            voltage = (1. if partial else 15.) if high else -15.
            yield Sample(t, 0., 0., voltage / 2, voltage)

    def test_ideal_reference_is_inside_every_observed_bracket(self):
        evidence = compare_phase(list(self.fixture()), step=self.step)
        self.assertEqual(evidence["edges"], 27)
        self.assertEqual(evidence["max_distance_s"], 0.)
        self.assertEqual(sum(evidence["beyond_one_frame"].values()), 0)

    def test_known_time_shift_and_lost_startup_state_are_detected(self):
        shifted = compare_phase(list(self.fixture(100e-6)), step=self.step)
        self.assertGreaterEqual(shifted["max_distance_s"], 90e-6)
        self.assertEqual(shifted["beyond_one_frame"]["48000"], 27)
        wrong_initial = compare_phase(list(self.fixture()), initial=0., step=self.step)
        self.assertGreater(wrong_initial["first_distance_s"], 400e-6)

    def test_lost_edges_and_bad_time_grid_refuse_instead_of_repairing(self):
        for samples in (list(self.fixture(partial=True)), list(self.fixture())[::2],
                        list(self.fixture())[:-2000]):
            with self.subTest(size=len(samples)), self.assertRaises(ValueError):
                compare_phase(samples, step=self.step)
