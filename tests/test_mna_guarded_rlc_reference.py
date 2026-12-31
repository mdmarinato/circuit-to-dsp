"""Reference-only guard witnesses must never emit an unqualified kernel."""
import unittest

import numpy as np

from scripts import check_mna_guarded_rlc_reference as study


class GuardedRlcReferenceTests(unittest.TestCase):
    def test_current_guard_and_independent_literal_control(self):
        self.assertEqual(study.current_guard(study.WEAK),
                         {"status": "guarded", "reason": study.GUARD})
        control = study.current_guard(study.MODERATE)
        self.assertEqual(control["status"], "accepted")
        self.assertTrue(control["declared_descriptor_matches"])
        self.assertFalse(control["nominal_descriptor_matches"])
        self.assertEqual(control["literal_vs_nominal_ulps"], [0., 0., 1.])
        self.assertEqual(control["nominal_matrix_peak_difference"]["G"], 0.)
        self.assertEqual(control["nominal_matrix_peak_difference"]["B"], 0.)
        self.assertGreater(control["nominal_matrix_peak_difference"]["C"], 0.)

    def test_decimal_reference_rejects_nonfinite_or_empty_input(self):
        for values in ([], [np.nan], [[1.]], [np.inf]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                study.decimal_dividers(study.WEAK, values, 64)

    @unittest.skipUnless(np.finfo(np.longdouble).eps < np.finfo(float).eps,
                         "Wide independent reference required")
    def test_long_reference_and_actual_cli_refusal(self):
        report = study.run()
        self.assertEqual(report["status"], "measured")
        self.assertEqual(report["population"], 2)
        self.assertEqual(report["short_samples"], 16384)
        self.assertEqual(report["long_samples"], 524288)
        self.assertEqual([r["flag"] for r in report["cli_refusals"]],
                         ["--mna-audit-rlc", "--mna-kernel-rlc"])
        for row in report["cli_refusals"]:
            self.assertEqual(row["status"], "refused")
            self.assertNotEqual(row["returncode"], 0)
            self.assertFalse(row["destination_exists"])
            self.assertEqual(row["reason"], study.GUARD)
        self.assertEqual(sum(len(r["probes"]) for r in report["cases"]), 6)
        for row in report["cases"]:
            for name, probe in row["probes"].items():
                with self.subTest(case=row["name"], probe=name):
                    self.assertTrue(probe["passed"])
                    self.assertLessEqual(probe["independent_prefix_ratio"], 1.)
                    self.assertEqual(probe["decimal64_sha256"], probe["decimal96_sha256"])
                    for p in probe["predictions"]:
                        self.assertTrue(p["estimate_within_long_capture"])
                        self.assertTrue(p["consistent_with_long_capture"])
                        self.assertLess(p["last_above_long_reference"],
                                        p["estimated_first_quiet_index"])
                        if row["name"] == study.WEAK.name:
                            self.assertGreater(p["estimated_first_quiet_index"], 16384)
