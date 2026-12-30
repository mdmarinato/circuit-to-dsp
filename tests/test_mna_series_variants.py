"""Deterministic non-impulse series RLC qualification, without default changes."""

from hashlib import sha256
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

import numpy as np

from scripts import check_mna_series_variants as variants

ROOT=Path(__file__).resolve().parents[1]


class PopulationTests(unittest.TestCase):
    def test_predeclared_population_and_seeded_stimulus(self):
        cases=variants.population()
        self.assertEqual(len(cases),16)
        self.assertEqual(sum(guard for _,_,guard in cases),1)
        self.assertEqual(len({sha256(variants.deck(case,order)).hexdigest() for case,order,_ in cases}),16)
        u=variants.stimulus()
        self.assertEqual(u.shape,(4096,))
        self.assertEqual(u[32],.125)
        self.assertTrue(np.all(u[2048:]==0))
        np.testing.assert_array_equal(u,variants.stimulus())
        np.testing.assert_array_equal(u,u.astype(np.float32).astype(float))

    def test_independent_kvl_on_non_impulse_reference(self):
        u=variants.stimulus()
        for case in variants.STRATA:
            with self.subTest(case=case.name):
                total=sum(variants.reference(case,output,u) for output in "RLC")
                np.testing.assert_allclose(total,u,atol=1e-12,rtol=0)

    def test_tool_error_cannot_be_counted_as_expected_guard(self):
        with patch.object(variants,"convert",side_effect=OSError("tool unavailable")):
            row=variants.run_case(variants.GUARD,variants.ORDERS[0],True)
        self.assertEqual(row["status"],"blocked")
        self.assertFalse(row["destination_exists"])


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and native C++ required.")
class CandidateVariantTests(unittest.TestCase):
    def test_real_weak_damping_control_refuses_before_publication(self):
        row=variants.run_case(variants.GUARD,variants.ORDERS[0],True)
        self.assertEqual(row["status"],"guarded",row)
        self.assertFalse(row["destination_exists"])

    def test_varied_passives_and_reordered_elements_use_full_candidate_gate(self):
        for case,order in ((variants.STRATA[2],variants.ORDERS[1]),
                           (variants.STRATA[0],variants.REVERSE[2])):
            with self.subTest(case=case.name,order=order):
                row=variants.run_case(case,order,False)
                self.assertEqual(row["status"],"passed",row)

    def test_nonimpulse_native_discrepancy_cannot_be_counted_as_pass(self):
        original=variants.render_native
        def altered(source,stimulus):
            audio,identity=original(source,stimulus)
            audio=audio.copy()
            audio[100]+=1e-6
            return audio,identity
        with patch.object(variants,"render_native",side_effect=altered):
            row=variants.run_case(variants.STRATA[0],variants.ORDERS[0],False)
        self.assertEqual(row["status"],"failed",row)
        self.assertGreater(row["metrics"]["candidate_native_vs_js_v"],1e-7)
        self.assertLess(row["metrics"]["candidate_js_vs_reference_v"],1e-10)
