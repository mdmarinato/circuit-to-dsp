import unittest

import numpy as np

from scripts.check_t_feedback_holdout import (
    GAIN_LIMIT_DB, PHASE_LIMIT_DEG, agree, analytic, frequency_grid, oracle,
)


class TFeedbackOracleTests(unittest.TestCase):
    def test_frozen_mathematics_and_independent_decks(self):
        hz, mapped = frequency_grid()
        self.assertEqual(len(hz), 64)
        self.assertEqual(tuple(hz[[0, -1]]), (20, 20000))
        self.assertTrue(np.all(mapped > hz))
        self.assertAlmostEqual(analytic(0, False).real, -1.1609)
        _, _, report = oracle()
        for agreement in report["math_vs_ngspice"].values():
            self.assertLess(agreement["max_gain_db"], GAIN_LIMIT_DB)
            self.assertLess(agreement["max_phase_deg"], PHASE_LIMIT_DEG)
        self.assertGreater(report["misplaced_shunt_vs_nominal"]["max_gain_db"], 1)

    def test_nonfinite_and_phase_mutants_do_not_pass(self):
        nominal = np.array([1 + 0j])
        with self.assertRaisesRegex(ValueError, "Nonfinite"):
            agree(np.array([complex("nan")]), nominal)
        with self.assertRaisesRegex(ValueError, "Frozen tolerance"):
            agree(-nominal, nominal)
