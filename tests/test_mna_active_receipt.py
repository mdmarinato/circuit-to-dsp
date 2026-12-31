"""Independent active report validation; incomplete is never promoted."""
from copy import deepcopy
from pathlib import Path
import shutil
import unittest

from scripts import check_mna_equilibrated_active as scaled
from scripts.verify_mna_active_receipt import verify,is_binary32

ROOT=Path(__file__).resolve().parents[1]


class Binary32Tests(unittest.TestCase):
    def test_binary32_marker_not_decimal_approximation(self):
        self.assertTrue(is_binary32(-0.5))
        self.assertTrue(is_binary32(0.0))
        self.assertFalse(is_binary32(0.1))
        self.assertFalse(is_binary32(float("inf")))
        self.assertFalse(is_binary32(True))


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class ReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=scaled.run()

    def test_complete_denominator_but_incomplete_native(self):
        result=verify(self.report)
        self.assertEqual(result,{"verified":True,"status":"incomplete","population":6,"js_qualified":6,
                                 "fully_qualified":2,"remeasured":False})

    def assert_refused(self,mutate):
        report=deepcopy(self.report)
        mutate(report)
        with self.assertRaises(ValueError):
            verify(report)

    def test_population_source_stimulus_and_gate_mutations(self):
        self.assert_refused(lambda r:r["cases"].pop())
        self.assert_refused(lambda r:r["cases"][0].update(input_sha256="0"*64))
        self.assert_refused(lambda r:r["cases"][0]["probes"]["node:a"].update(source_sha256="0"*64))
        self.assert_refused(lambda r:r["cases"][3]["probes"]["node:raw"].update(native_passed=True))
        self.assert_refused(lambda r:r.update(status="passed"))

    def test_floor_pair_hash_and_binary32_mutations(self):
        def p(r):return r["cases"][3]["probes"]["node:raw"]
        self.assert_refused(lambda r:p(r)["float32_floor_witness"].update(left_sha256="0"*64))
        self.assert_refused(lambda r:p(r)["float32_floor_witness"].update(right=0.1))
        self.assert_refused(lambda r:p(r).update(float32_output_floor=0.))
        self.assert_refused(lambda r:p(r).update(native_waveform_limit=1.))
        self.assert_refused(lambda r:p(r)["native_waveform_witness"].update(index=8192))

    def test_complex_and_conservation_mutations(self):
        self.assert_refused(lambda r:r["cases"][0]["probes"]["voltage_branch:VIN"]["js"][0].__setitem__(0,1.))
        self.assert_refused(lambda r:r["cases"][0]["conservation"]["js"].update(passed=False))
        self.assert_refused(lambda r:r["cases"][0]["probes"]["node:a"]["algebraic_equilibration"].update(scaled_condition=0.))
