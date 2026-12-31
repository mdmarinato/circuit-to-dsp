"""Nonimpulse receipt re-derives full reference and binds compact witnesses."""
from copy import deepcopy
from pathlib import Path
import shutil
import unittest

import numpy as np

from scripts import check_mna_active_nonimpulse as study
from scripts.verify_mna_active_nonimpulse_receipt import verify

ROOT=Path(__file__).resolve().parents[1]
WIDE=np.finfo(np.longdouble).eps<np.finfo(float).eps


class RatioWitnessTests(unittest.TestCase):
    def test_peak_ratio_can_differ_from_peak_absolute(self):
        ref=np.array([100.,0.])
        actual=np.array([100.00001,.000001])
        w=study.ratio_witness(actual,ref,unit="V/V",atol=1e-8,rtol=1e-6)
        self.assertEqual(w["index"],1)
        self.assertAlmostEqual(w["peak_ratio"],100.)


@unittest.skipUnless(WIDE and (ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Wide reference arithmetic, pinned Vult, Node and C++ required")
class NonimpulseReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=study.run()

    def test_valid_incomplete_population(self):
        self.assertEqual(verify(self.report),{"verified":True,"status":"incomplete","population":6,"probes":52,
                         "ordinary_qualified":52,"js_qualified":52,"native_qualified":49,"fully_qualified":3,"remeasured":False})

    def assert_refused(self,mutate):
        report=deepcopy(self.report)
        mutate(report)
        with self.assertRaises(ValueError):
            verify(report)

    def test_fixture_source_and_reference_mutations(self):
        self.assert_refused(lambda r:r["cases"].pop())
        self.assert_refused(lambda r:r["cases"][0].update(input_sha256="0"*64))
        self.assert_refused(lambda r:r["cases"][0]["probes"]["node:a"].update(ordinary_source_sha256="0"*64))
        self.assert_refused(lambda r:r["cases"][0]["probes"]["node:a"]["ordered_reference"].update(right_sha256="0"*64))
        self.assert_refused(lambda r:r["cases"][0]["probes"]["node:a"]["ordered_reference_ratio"].update(reference=1.))

    def test_ratio_floor_tail_and_flags_fail_closed(self):
        def p(r):return r["cases"][2]["probes"]["node:raw"]
        self.assert_refused(lambda r:p(r)["ordered_reference_ratio"].update(peak_ratio=0.))
        self.assert_refused(lambda r:p(r)["float32_floor"].update(right=.1))
        self.assert_refused(lambda r:p(r).update(native_terminal=.1))
        self.assert_refused(lambda r:p(r).update(native_passed=True))
        self.assert_refused(lambda r:r.update(status="passed"))
