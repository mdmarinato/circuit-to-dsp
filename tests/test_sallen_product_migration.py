"""Frozen migration study refuses misleading success and records eligibility."""
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

import numpy as np

from scripts import check_sallen_product_migration as audit
from scripts.check_mna_sallen_key import STRATA,deck

ROOT=Path(__file__).resolve().parents[1]


class PopulationTests(unittest.TestCase):
    def test_population_and_stimulus_are_frozen_and_bounded(self):
        from hashlib import sha256
        population=[deck(s,reverse=reverse) for s,reverse in audit.POPULATION]
        self.assertEqual(len(population),18)
        self.assertEqual(len(set(population)),18)
        signal=audit.migration_stimulus()
        self.assertEqual(signal.shape,(65536,))
        self.assertLessEqual(np.max(abs(signal)),.125)
        self.assertTrue(np.all(signal[32768:]==0))
        self.assertTrue(np.array_equal(signal*262144,np.round(signal*262144)))
        self.assertEqual(sha256(signal.astype("<f8").tobytes()).hexdigest(),
                         "d365350b81d8ad6e216afa6217758d78a07cd181540ad778991c1e9d71e8042e")

    def test_decimal_reference_matches_at_two_precisions(self):
        values=audit.migration_stimulus()[:5000]
        a=audit.decimal_reference(STRATA[2],values,64)
        b=audit.decimal_reference(STRATA[2],values,96)
        self.assertLessEqual(audit.peak(a,b),1e-14)
        self.assertGreater(np.max(abs(a)),0.)

    def test_any_eligible_failure_or_unclassified_row_prevents_migration(self):
        all_controls=[{"status":"guarded"}]*3
        def row(case,reverse=False):
            return {"status":"passed","baseline":{"status":"passed"},"candidate_passed":True}
        with patch.object(audit,"controls",return_value=all_controls):
            with patch.object(audit,"evaluate",side_effect=row):
                self.assertEqual(audit.run()["status"],"passed")
            def fails(case,reverse=False):
                result=row(case,reverse)
                if case==STRATA[2]:
                    result.update(status="failed",candidate_passed=False)
                return result
            with patch.object(audit,"evaluate",side_effect=fails):
                result=audit.run()
                self.assertEqual(result["status"],"incomplete")
                self.assertEqual(result["eligible"],18)
                self.assertEqual(result["qualified"],17)
            with patch.object(audit,"evaluate",return_value={"status":"blocked","candidate_passed":False}):
                self.assertEqual(audit.run()["status"],"incomplete")


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file()
                     and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class RealMigrationTests(unittest.TestCase):
    def test_low_corner_full_migration_and_actual_context_size(self):
        result=audit.evaluate(STRATA[2])
        self.assertEqual(result["baseline"]["status"],"passed",result)
        self.assertTrue(result["candidate_passed"],result)
        self.assertLessEqual(result["metrics"]["reference_precision_convergence_v"],1e-14)
        self.assertLessEqual(result["metrics"]["candidate_js_vs_reference_v"],1e-10)
        self.assertGreater(result["candidate_context_bytes"],result["original_context_bytes"])
        self.assertTrue(result["original_wrapper"]["wrapper_passed"])
        self.assertTrue(result["candidate_wrapper"]["wrapper_passed"])
        self.assertEqual(result["candidate_passed"],result["status"]=="passed")

    def test_high_frequency_candidate_does_not_silently_qualify(self):
        result=audit.evaluate(audit.NOVEL[8])
        self.assertEqual(result["baseline"]["status"],"passed",result)
        self.assertFalse(result["candidate_passed"],result)
        self.assertGreater(result["metrics"]["candidate_native_vs_js_v"],1e-7)

    def test_candidate_measurement_failure_retains_original_denominator(self):
        with patch.object(audit,"qualify_candidate",side_effect=ValueError("injected failure")):
            result=audit.evaluate(STRATA[0])
        self.assertEqual(result["baseline"]["status"],"passed")
        self.assertFalse(result["candidate_passed"])
        self.assertEqual(result["status"],"blocked")
