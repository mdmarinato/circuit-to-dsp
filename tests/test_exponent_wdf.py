"""Check native WDF export through the exponent-literal import path."""
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

import numpy as np

from circuit2dsp.circuit_graph import parse_netlist
from circuit2dsp.wdf import studio_wdf, wdf_namespace
from circuit2vult.wdf import FACTORS, FS, render

FIXED = "R1 in a 560\nL1 a out 0.068\nC1 out 0 0.000000022\nR2 out 0 2200"
EXPONENT = "R1 in a 5.6e2\nL1 a out 6.8e-2\nC1 out 0 2.2e-8\nR2 out 0 2.2e3"
HZ = np.array([0, 137, 997, 4079, 8069])


def native_impulses(deck):
    graph = parse_netlist(deck)
    with TemporaryDirectory() as tmp:
        return render(Path(tmp), studio_wdf(graph)["cpp"], wdf_namespace(graph))


def response(samples, rate):
    return np.exp(-2j * np.pi * HZ[:, None] * np.arange(len(samples)) / rate) @ samples


def oracle(rate):
    # Series R+L into parallel R+C. Prewarp only the reference frequency,
    # using the actual WDF sample rate rather than a fixed 48 kHz clock.
    s = 2j * rate * np.tan(np.pi * HZ / rate)
    return 1 / (1 + (560 + 0.068 * s) * (1 / 2200 + 22e-9 * s))


class ExponentWdfTest(TestCase):
    @skipUnless(shutil.which("c++"), "requires a C++17 compiler")
    def test_loaded_rlc_matches_at_four_rates_and_wrong_exponent_does_not(self):
        self.assertEqual(studio_wdf(parse_netlist(FIXED)), studio_wdf(parse_netlist(EXPONENT)))
        expected = native_impulses(EXPONENT)
        mutant = native_impulses(EXPONENT.replace("2.2e-8", "2.2e-11"))
        self.assertEqual(len(expected), len(FACTORS))
        self.assertEqual(len(mutant), len(FACTORS))
        for factor, output, wrong in zip(FACTORS, expected, mutant, strict=True):
            rate = FS * factor
            with self.subTest(rate=rate):
                target = oracle(rate)
                np.testing.assert_allclose(response(output, rate), target, rtol=0, atol=1e-10)
                self.assertGreater(np.max(np.abs(response(wrong, rate) - target)), 0.25)
