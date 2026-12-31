"""Separate frozen ideal active qualification and fail-closed gate controls."""

from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

import numpy as np

from scripts import check_mna_sallen_key as audit
from scripts import check_mna_reduction as passive

ROOT=Path(__file__).resolve().parents[1]


class ScopeTests(unittest.TestCase):
    def test_plain_rc_and_rlc_scopes_still_refuse_ideal_active_fixture(self):
        data=audit.deck(audit.STRATA[0])
        with self.assertRaises(ValueError):
            passive.checked_model(data)
        with self.assertRaises(ValueError):
            passive.checked_rlc_model(data)
        with self.assertRaisesRegex(ValueError,"unity-gain follower"):
            audit.checked_model(audit.deck(audit.STRATA[0],broken=True))

    def test_reversed_passive_order_preserves_analytic_reference(self):
        u=audit.series_nonimpulse_stimulus()
        case=audit.STRATA[0]
        reference=audit.analytic(case,u)
        self.assertEqual(reference.shape,u.shape)
        self.assertTrue(np.isfinite(reference).all())
        _,a=audit.checked_model(audit.deck(case))
        _,b=audit.checked_model(audit.deck(case,reverse=True))
        # Different node order/storage coordinates are allowed; characterize
        # the actual transfer rather than compare raw matrices.
        from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
        for z in (np.exp(-.01j),np.exp(-.4j),np.exp(-2j)):
            values=[]
            for model in (a,b):
                k=reduce_independent_storage(model,"out")
                values.append(np.asarray(k.observe)@np.linalg.solve(np.eye(2)-z*np.asarray(k.transition),
                                  np.asarray(k.drive)*(1+z))+k.direct)
            np.testing.assert_allclose(values[0],values[1],atol=1e-12,rtol=1e-10)


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required.")
class NativeQualificationTests(unittest.TestCase):
    def test_high_corner_real_product_and_candidate_pass(self):
        row=audit.audit_case(audit.STRATA[-1])
        self.assertEqual(row["status"],"passed",row)
        self.assertTrue(row["candidate_nonimpulse_passed"])
        self.assertTrue(row["product_nonimpulse_passed"])

    def test_positive_feedback_and_near_static_product_controls(self):
        feedback,slow=audit.controls()
        self.assertEqual(feedback["status"],"guarded")
        self.assertEqual(slow["status"],"guarded",slow)
        self.assertEqual(slow["experimental_guard"],"accepted")
        self.assertIn("measurable tail",slow["reason"])
        self.assertFalse(slow["destination_exists"])

    def test_mutated_native_nonimpulse_cannot_pass(self):
        original=audit.render_native
        def mutate(source,values):
            audio,identity=original(source,values)
            audio=audio.copy();audio[100]+=1e-6
            return audio,identity
        with patch.object(audit,"render_native",side_effect=mutate):
            row=audit.audit_case(audit.STRATA[-1])
        self.assertEqual(row["status"],"failed")
        self.assertFalse(row["candidate_nonimpulse_passed"])
        self.assertFalse(row["product_nonimpulse_passed"])
