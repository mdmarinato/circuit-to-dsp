"""Long reference evidence must not be conflated with the original capture gate."""
from pathlib import Path
import shutil
import unittest

import numpy as np

from circuit2vult.validate import MAX_AC_IMPULSE_SAMPLES,AC_IMPULSE_TAIL_LIMIT
from scripts import check_sallen_tail_diagnostic as tail
from scripts import check_sallen_ordered_holdout as holdout
from scripts import check_sallen_product_migration as migration

ROOT=Path(__file__).resolve().parents[1]
CASES={case.name:case for case,_ in holdout.POPULATION}


class EnvelopeTests(unittest.TestCase):
    def test_predicted_tail_sensitive_to_damping_and_original_bound_unchanged(self):
        control=tail.pole_envelope(CASES["slow_high_q"])
        self.assertLess(control["estimated_window_end_exclusive"],MAX_AC_IMPULSE_SAMPLES)
        for name in ("extreme_fast_weak_damping","extreme_slow_corner"):
            row=tail.pole_envelope(CASES[name])
            self.assertGreater(row["estimated_window_end_exclusive"],MAX_AC_IMPULSE_SAMPLES)
            self.assertTrue(row["estimate_not_interval_certificate"])
        self.assertEqual(MAX_AC_IMPULSE_SAMPLES,65536)
        self.assertEqual(AC_IMPULSE_TAIL_LIMIT,1e-12)

    def test_complex_pole_envelope_matches_finite_reference(self):
        case=CASES["extreme_fast_weak_damping"]
        u=np.zeros(1024);u[0]=1.
        ref=migration.decimal_reference(case,u)
        bound=tail.pole_envelope(case)
        envelope=float(bound["coefficient_bound"])*float(bound["radius"])**np.arange(len(ref)-1)
        self.assertTrue(np.all(abs(ref[1:])<=envelope*(1.+1e-12)))


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class RealTailDiagnosticTests(unittest.TestCase):
    def test_original_refusal_preserved_despite_independent_diagnostic(self):
        row=tail.audit_case(CASES["extreme_slow_corner"])
        self.assertEqual(row["ordinary_gate"]["status"],"guarded")
        self.assertGreater(row["reference_tail_at_product_limit"],AC_IMPULSE_TAIL_LIMIT)
        self.assertTrue(row["quiet_window_observed"])
        self.assertEqual(set(row["forms"]),{"ordinary","direct","signed"})
