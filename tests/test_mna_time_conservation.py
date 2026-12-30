"""Independent temporal passive constraints and real negative controls."""
from pathlib import Path
import shutil
import unittest

import numpy as np

from scripts import check_mna_time_conservation as study
from scripts import check_mna_active_conservation as active
from scripts import check_mna_reduction as audit
from scripts import check_mna_series_variants as rlc

ROOT=Path(__file__).resolve().parents[1]
WIDE=np.finfo(np.longdouble).eps<np.finfo(float).eps


class TemporalPrimitives(unittest.TestCase):
    def test_zero_prior_and_paired_difference(self):
        x=np.array([1.,2.,-1.])
        np.testing.assert_array_equal(study.paired(x),[1.,3.,1.])
        np.testing.assert_array_equal(study.difference(x),[1.,1.,-3.])


@unittest.skipUnless(WIDE and (ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Wide reference, pinned Vult, Node and C++ required")
class TemporalRealTests(unittest.TestCase):
    def test_rc_conservation_cannot_override_a_terminal_refusal(self):
        case=study.RC[-1]
        row=study.measure(case,active.build(case))
        self.assertEqual(row["status"],"incomplete")
        self.assertTrue(all(r["passed"] for r in row["relations"].values()))
        self.assertTrue(all(row["controls"].values()))
        self.assertFalse(row["probes"]["node:middle"]["js_passed"])

    def test_mixed_unit_rlc_graph_and_orientation_controls(self):
        stratum,order=study.RLC[0]
        case=study.series_case(stratum,order)
        _,model=audit.checked_rlc_model(rlc.deck(stratum,order))
        case=active.Case(case.name,tuple(active.Part(p.name if p.kind=="V" else p.name.lower(),p.kind,p.nodes,p.value) for p in case.parts))
        row=study.measure(case,model)
        self.assertEqual(row["status"],"passed")
        self.assertIn("inductor:l1",row["relations"]["native"]["constitutive"])
        self.assertIn("in",row["relations"]["native"]["kcl"])
        self.assertTrue(all(row["controls"].values()))
