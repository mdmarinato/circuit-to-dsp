"""Check the optional Lcapy reference and the comparison boundaries."""

from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

import numpy as np

from circuit2vult.automatic import read_components
from scripts import compare_symbolic as bench


class SymbolicTests(TestCase):
    def test_only_generated_identifiers_and_exact_fractions(self):
        graph = read_components(b"R_secret in foo_bar 4k7\nLx foo_bar out 10mH\nCy out 0 47nF")
        self.assertEqual(bench.symbolic_deck(graph),
                         "R1 1 3 4700\nL2 3 2 1/100\nC3 2 0 47/1000000000")

    def test_no_substitution_for_unsupported_parts_or_ports(self):
        for data in (b"VR1 in out 1k\nC1 out 0 10n", b"D1 in out DSI\nR1 out 0 1k",
                     b"O1 out out in\nR1 out 0 1k", b"R1 in a 1k\nC1 a 0 10n"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                bench.symbolic_deck(read_components(data))

    def test_invalid_response_cannot_count_as_a_detected_mutation(self):
        signal = np.ones_like(bench.HZ)
        for invalid in (signal[:1], signal * np.nan, signal * 0):
            with self.assertRaises(ValueError):
                bench.compare(invalid, signal)
        self.assertFalse(bench.compare(-signal, signal)["passed"])

    def test_missing_examples_are_unverified(self):
        with TemporaryDirectory() as temp:
            result = bench.report(Path(temp))
        self.assertFalse(result["passed"])
        self.assertEqual(len(result["cases"]), 9)
        self.assertEqual({c["status"] for c in result["cases"].values()}, {"unverified"})

    def test_undetected_mutation_fails_the_case(self):
        signal = np.ones_like(bench.HZ)
        with patch.object(bench, "transfer", return_value=("1", signal, signal)), \
                patch.object(bench, "ac_responses", return_value={"out": signal}), \
                patch.object(bench, "compiled", return_value={"passed": True}):
            result = bench.measure((bench.ROOT / "examples/bridge_rc.cir").read_bytes(), control=True)
        self.assertEqual(result["status"], "failed")

    @skipUnless(find_spec("lcapy") and find_spec("sympy"), "optional Lcapy environment required")
    def test_nine_nominal_and_mapped_checks_and_bridge_mutation(self):
        result = bench.report(bench.ROOT / "examples")
        cases = result["cases"]
        self.assertTrue(result["passed"], cases)
        self.assertEqual(len(cases), 9)
        self.assertEqual(cases["rc_low_pass.cir"]["transfer_s"], "1000/(s + 1000)")
        self.assertEqual(cases["series_rlc_band_pass.cir"]["transfer_s"],
                         "3000*s/(s**2 + 3000*s + 100000000)")
        bridge = cases["bridge_rc.cir"]
        self.assertTrue(bridge["ngspice_vs_nominal"]["passed"])
        self.assertTrue(bridge["vult_vs_mapped"]["passed"])
        self.assertFalse(bridge["bridge_c1_plus_1_percent"]["passed"])
