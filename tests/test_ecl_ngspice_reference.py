from copy import deepcopy
import unittest

import numpy as np

from scripts.check_ecl_ngspice_reference import check_controls, compare, deck, summarize


class ECLNgspiceTest(unittest.TestCase):
    def test_pin_control_changes_only_q2_and_saved_state_stays_distinct(self):
        nominal = deck(4474, True, False)
        self.assertEqual(nominal.replace("Q2 out 0 emit MOD", "Q2 0 out emit MOD"),
                         deck(4474, True, True))
        cleared = deck(4474, False, False)
        self.assertIn("Ltank out 0 .1 IC=0", cleared)
        self.assertIn("Ctank out 0 50u IC=0", cleared)
        self.assertIn("Q1 0 out emit MOD", nominal)

    def test_grid_and_storage_guard(self):
        trace = np.array([[.0001, 0., -.57, 0.], [.3, -.4, -.57, .001], [.6, .4, -.57, .001]])
        summary = summarize(trace, .3, False)
        self.assertAlmostEqual(summary["strong_crossings"]["first_rising_s"], .5625)
        with self.assertRaises(ValueError):
            summarize(trace, .3, True)
        with self.assertRaises(ValueError):
            summarize(trace[:-1], .3, False)

    def test_metrics_do_not_allow_frequency_to_cover_lost_swing(self):
        strong = {"strong_crossings": {"first_rising_s": .011, "late_crossings": 14, "late_frequency_hz": 71.1},
                  "late_peak_to_peak_v": 1.19}
        self.assertEqual(set(compare(strong, strong).values()), {0.})
        misleading = deepcopy(strong)
        misleading["late_peak_to_peak_v"] = .185
        with self.assertRaisesRegex(ValueError, "exceeded"):
            compare(misleading, strong)
        weak = {"strong_crossings": {"first_rising_s": None, "late_crossings": 0},
                "zero_crossings": {"late_crossings": 14}, "late_peak_to_peak_v": .00185}
        cases = {"damped": weak, "wrong_q2_pins": {**weak, "late_peak_to_peak_v": .185}}
        check_controls(cases)
        cases["wrong_q2_pins"] = {**weak, "late_peak_to_peak_v": 1.19}
        with self.assertRaisesRegex(ValueError, "weak ringing"):
            check_controls(cases)
