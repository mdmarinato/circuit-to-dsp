"""Experimental two-word coefficient enclosure and high-Q falsifiers."""
from fractions import Fraction
from pathlib import Path
import shutil
import struct
import unittest

from circuit2dsp.kicad_spice import read_uploaded_netlist
from circuit2dsp.sallen_precision import (split_coefficient,split_bounds,_guard_direct,_guard_delta,
                                          experimental_two_word_sallen_source)
from circuit2dsp.second_order import SecondOrderPrecisionError
from scripts import check_sallen_two_word as audit
from scripts import check_sallen_signed_migration as prior
from scripts.check_mna_sallen_key import STRATA,deck

ROOT=Path(__file__).resolve().parents[1]


class TwoWordScopeTests(unittest.TestCase):
    def test_coarse_literals_exact_and_effective_enclosure_covers_both_words(self):
        for value in (-1.999123456789,0.000012345678901,0.999994321,2.345678901234):
            high,low=split_coefficient(value)
            self.assertEqual(high,struct.unpack(">f",struct.pack(">f",high))[0])
            self.assertAlmostEqual(high+low,value)
            native=Fraction(struct.unpack(">f",struct.pack(">f",high))[0])+Fraction(
                struct.unpack(">f",struct.pack(">f",low))[0])
            lo,hi=split_bounds(value)
            self.assertLessEqual(lo,native)
            self.assertGreaterEqual(hi,native)
        with self.assertRaises(SecondOrderPrecisionError):
            _guard_direct(2.,-1.)
        with self.assertRaises(SecondOrderPrecisionError):
            _guard_delta(0.,.1)

    def test_previous_population_is_partitioned_and_no_failed_case_dropped(self):
        self.assertEqual(len(audit.RETAINED)+len(audit.EXCLUDED),28)
        self.assertEqual(len(audit.HOLDOUT),5)
        names={case.name+("-reversed" if rev else "") for case,rev in audit.RETAINED}
        self.assertTrue({"boundary_high_q_below","boundary_high_q_above","fast_weak_damping",
                         "boundary_high_q_below-reversed"}<=names)
        self.assertTrue(all(audit.high_q(case) for case in audit.HOLDOUT))

    def test_non_high_q_and_wrong_feedback_do_not_export(self):
        graph=read_uploaded_netlist(deck(STRATA[-1]))
        with self.assertRaisesRegex(ValueError,"high-Q"):
            experimental_two_word_sallen_source(graph,form="direct")
        wrong=read_uploaded_netlist(deck(STRATA[0],broken=True))
        with self.assertRaises(ValueError):
            experimental_two_word_sallen_source(wrong,form="signed")


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file()
                     and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class NativeTwoWordTests(unittest.TestCase):
    def test_boundary_direct_and_fast_signed_are_separate_passes(self):
        for case,form in ((prior.HOLDOUT[2],"direct"),(prior.HOLDOUT[4],"signed")):
            with self.subTest(case=case.name,form=form):
                row=audit.evaluate(case,form=form)
                self.assertTrue(row["candidate_passed"],row)
                self.assertLessEqual(row["metrics"]["candidate_js_vs_reference_v"],1e-10)
                self.assertLessEqual(row["metrics"]["candidate_native_vs_js_v"],1e-7)
                self.assertEqual(row["candidate_context_bytes"],24)
                self.assertTrue(row["candidate_wrapper"]["wrapper_passed"])
