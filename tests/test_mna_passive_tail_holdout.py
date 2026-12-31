"""Prospective tail holdouts retain blocked and extrapolated observations."""
import unittest
import numpy as np
from scripts import check_mna_passive_tail_holdout as holdout
from scripts import check_mna_passive_tail_envelope as study


class PassiveTailHoldoutTests(unittest.TestCase):
    def test_fixed_population_and_legitimate_repeated_rc_guard(self):
        self.assertEqual(len(holdout.RC),3)
        self.assertEqual(len(holdout.RLC),5)
        self.assertEqual(holdout.guard()["status"],"guarded")
        self.assertIn("Near-repeated",holdout.guard()["reason"])

    @unittest.skipUnless(np.finfo(np.longdouble).eps<np.finfo(float).eps,
                         "Wide independent reference required")
    def test_observed_holdouts_preserve_original_guard_and_extrapolation(self):
        report=holdout.run()
        self.assertEqual(report["population"],8)
        self.assertEqual(report["status"],"incomplete")
        blocked=[row for row in report["cases"] if row["status"]=="blocked"]
        self.assertEqual([row["name"] for row in blocked],["long_weak_damping-RLC"])
        self.assertIn("Two-state coefficient or pole exceeds",blocked[0]["reason"])
        self.assertEqual(report["observations"],27)
        self.assertEqual(report["estimates_outside_capture"],14)
        for case in report["cases"]:
            if "probes" not in case:
                continue
            for probe in case["probes"].values():
                self.assertTrue(probe["passed"],probe)
                for p in probe["predictions"]:
                    if not p["estimate_within_capture"]:
                        self.assertGreaterEqual(p["estimated_first_quiet_index"],study.SAMPLES)
                        self.assertEqual(p["finite_last_above_index"],study.SAMPLES-1)
