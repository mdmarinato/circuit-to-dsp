"""Separate modal tail estimates from finite capture and product decisions."""
import math
import unittest

import numpy as np

from scripts import check_mna_passive_tail_envelope as study
from scripts import check_mna_ordered_rc as rc


class PassiveTailEnvelopeTests(unittest.TestCase):
    def test_independent_grounded_ladder_poles(self):
        r,c=10000.,47e-9
        case=rc.fixture("symmetric","grounded",r,r,c,c)
        continuous,discrete=study.rc_poles(case)
        wanted=sorted((-(3+math.sqrt(5))/(2*r*c),-(3-math.sqrt(5))/(2*r*c)))
        np.testing.assert_allclose(sorted(p.real for p in continuous),wanted,rtol=1e-13,atol=0.)
        self.assertTrue(all(0<abs(p)<1 and p.imag==0. for p in discrete))

    def test_guards_repeated_nondecaying_and_dependent_cases(self):
        self.assertTrue(all(row["status"]=="guarded" for row in study.guard_controls()))
        with self.assertRaisesRegex(ValueError,"Near-repeated"):
            study.discrete_poles((-1+0j,-1+0j))
        with self.assertRaises(ValueError):
            study.discrete_poles((1+0j,-1+0j))

    def test_actual_tail_mutation_cannot_be_explained_by_initial_fit(self):
        poles=(.99+0j,.9+0j)
        n=np.arange(study.SAMPLES-study.START)
        reference=np.zeros(study.SAMPLES)
        reference[study.START:]=(.2*poles[0]**n-.1*poles[1]**n).real
        good=study.modal_witness(reference,poles,unit="V/V")
        self.assertTrue(good["passed"])
        self.assertTrue(all(row["consistent_with_capture"] for row in good["predictions"]))
        reference[12000]+=1e-3
        altered=study.modal_witness(reference,poles,unit="V/V")
        self.assertFalse(altered["passed"])
        self.assertGreater(altered["envelope_excess_ratio"],1.)

    @unittest.skipUnless(np.finfo(np.longdouble).eps<np.finfo(float).eps,"Wide independent MNA reference required")
    def test_frozen_full_study_and_original_slow_controls(self):
        result=study.run()
        self.assertEqual(result["status"],"measured",result)
        self.assertEqual(len(result["cases"]),10)
        self.assertEqual(sum(len(r["probes"]) for r in result["cases"]),40)
        slow=next(r for r in result["cases"] if r["name"]=="grounded_asym")
        self.assertGreater(max(p["predictions"][0]["estimated_first_quiet_index"] for p in slow["probes"].values()),4096)
        fast=next(r for r in result["cases"] if r["name"]=="grounded")
        self.assertLess(max(p["predictions"][0]["estimated_first_quiet_index"] for p in fast["probes"].values()),4096)
        for row in result["cases"]:
            for probe in row["probes"].values():
                self.assertTrue(probe["passed"])
                self.assertTrue(all(p["estimate_within_capture"] for p in probe["predictions"]))
