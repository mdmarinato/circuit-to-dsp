"""Prospective denominator and signed-transition controls for ordered pair forms."""
from pathlib import Path
import shutil
import unittest

from circuit2dsp.kicad_spice import read_uploaded_netlist
from scripts import check_sallen_ordered_holdout as holdout
from scripts import check_sallen_two_word as prior
from scripts.check_mna_sallen_key import deck

ROOT=Path(__file__).resolve().parents[1]


class HoldoutScopeTests(unittest.TestCase):
    def test_frozen_denominator_and_prospective_identities(self):
        self.assertEqual(len(holdout.POPULATION),12)
        names=[c.name+("-reversed" if r else "") for c,r in holdout.POPULATION]
        self.assertEqual(len(set(names)),12)
        self.assertTrue(all(prior.high_q(c) for c,_ in holdout.POPULATION))
        old={(c.literals,r) for c,r in prior.POPULATION}
        self.assertFalse(any((c.literals,r) in old for c,r in holdout.POPULATION))
        for c,r in holdout.POPULATION:
            read_uploaded_netlist(deck(c,reverse=r))

    def test_signed_transition_straddles_one(self):
        cases={c.name:c for c,_ in holdout.POPULATION}
        def q(c):return c.r1*c.r2*c.c1*c.c2*96000**2
        self.assertLess(q(cases["signed_transition_low"]),1.)
        self.assertGreater(q(cases["signed_transition_high"]),1.)


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class HoldoutNativeTests(unittest.TestCase):
    def test_signed_transition_both_sides_real_gates(self):
        for case,reverse in holdout.POPULATION:
            if case.name in ("signed_transition_low","signed_transition_high"):
                with self.subTest(case=case.name):
                    row=prior.evaluate(case,reverse=reverse,form="signed",ordered=True)
                    self.assertTrue(row["candidate_passed"],row.get("status"))
                    self.assertLessEqual(row["metrics"]["candidate_native_vs_js_v"],1e-7)
