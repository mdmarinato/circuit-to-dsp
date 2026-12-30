"""Explicit binary operation boundaries are observable in generated C++."""
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
from circuit2vult.vultgen.linear_two_word import two_word_source
from scripts import check_mna_active_conservation as active

ROOT=Path(__file__).resolve().parents[1]


class OrderedSourceTests(unittest.TestCase):
    def test_explicit_mode_and_original_candidate_not_replaced(self):
        k=reduce_independent_storage(active.build(active.POPULATION[4]),"raw",equilibrate=True)
        self.assertNotIn("p0_e0",two_word_source(k))
        self.assertIn("p0_e0",two_word_source(k,ordered=True))
        with self.assertRaises(ValueError):
            active.evaluate(active.POPULATION[0],ordered=True)


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class NativeOrderedTests(unittest.TestCase):
    def test_generated_cpp_keeps_operation_boundaries(self):
        k=reduce_independent_storage(active.build(active.POPULATION[4]),"raw",equilibrate=True)
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            (folder/"Circuit.vult").write_text(two_word_source(k,ordered=True))
            subprocess.run([str(ROOT/"node_modules/.bin/vultc"),"-samplerate","48000","-ccode","-o","circuit","Circuit.vult"],
                           cwd=folder,check=True,timeout=30,capture_output=True)
            cpp=(folder/"circuit.cpp").read_text()
        for expression in ("input_e = (input_ae + input_be);",
                           "p0_e0 = (p0_ph + (- p0_prod));",
                           "p0_e1 = (p0_e0 + p0_pl);",
                           "p0_err = (p0_e3 + p0_ll);",
                           "p0_e = (p0_ae + p0_be);"):
            with self.subTest(expression=expression):
                self.assertIn(expression,cpp)

    def test_ordered_follower_holdout_recovers_representable_outputs(self):
        candidate=active.evaluate(active.POPULATION[4],equilibrate=True,two_word=True,ordered=True)
        self.assertTrue(all(p["js_passed"] for p in candidate["probes"].values()))
        self.assertTrue(all(p["native_passed"] for p in candidate["probes"].values()),candidate["status"])
        self.assertTrue(all(c["passed"] for c in candidate["conservation"].values()))
        self.assertEqual(candidate["status"],"passed")

    def test_unrepresentable_inverting_gate_is_not_overridden(self):
        candidate=active.evaluate(active.POPULATION[3],equilibrate=True,two_word=True,ordered=True)
        for label in ("node:raw","voltage_branch:Eraw"):
            p=candidate["probes"][label]
            self.assertGreater(p["float32_output_floor"],p["native_waveform_limit"])
            self.assertFalse(p["native_passed"])
