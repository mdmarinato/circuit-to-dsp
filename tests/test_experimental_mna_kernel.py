"""Compare an actual compiled, bounded MNA kernel with independent references."""

from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from circuit2vult.vultgen.linear import LinearCircuitToVult
from circuit2vult.vultgen.linear_kernel import reduce_one_grounded_capacitor
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import ac_responses

ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "node_modules/.bin/vultc"
DECK = """.netlist
R1 in ctrl 2k
R2 ctrl 0 6k
G1 0 pole in ctrl 0.0008
R3 pole 0 12k
C1 pole 0 47n
E1 out 0 pole in 0.5
R4 out 0 10k
.end"""
FS = 48000
SAMPLES = 8192
HZ = np.array([20., 100., 500., 1000., 4000., 12000., 20000.])


def fixture(gm=.0008, capacitor=47e-9):
    x = LinearCircuitToVult()
    x.add_vsource("VIN", "in", "0")
    x.add_resistor("R1", "in", "ctrl", 2000)
    x.add_resistor("R2", "ctrl", "0", 6000)
    x.add_vccs("G1", "0", "pole", "in", "ctrl", gm)
    x.add_resistor("R3", "pole", "0", 12000)
    x.add_capacitor("C1", "pole", "0", capacitor)
    x.add_vcvs("E1", "out", "0", "pole", "in", .5)
    x.add_resistor("R4", "out", "0", 10000)
    return x


def analytic_samples(stimulus):
    # Direct, independently derived scalar RC recurrence.
    alpha = 1 / (2 * FS * 12000 * 47e-9)
    beta = .0008 / (4 * 2 * FS * 47e-9)
    cap, old = 0., 0.
    result = []
    for value in stimulus:
        cap = ((1-alpha)*cap + beta*(value+old))/(1+alpha)
        result.append(.5*(cap-value))
        old = value
    return np.array(result)


class ReductionTests(unittest.TestCase):
    def test_reduced_coefficients_and_direct_path(self):
        kernel = reduce_one_grounded_capacitor(fixture().build_mna(), "out")
        stimulus = np.r_[np.ones(50), np.full(90, -.5), np.zeros(750)]
        cap, old, actual = 0., 0., []
        for value in stimulus:
            cap = kernel.pole*cap + kernel.drive*(value+old)
            actual.append(kernel.observe*cap + kernel.direct*value)
            old = value
        np.testing.assert_allclose(actual, analytic_samples(stimulus), atol=1e-12, rtol=0)
        self.assertAlmostEqual(kernel.direct, -.5)
        self.assertAlmostEqual(kernel.observe, .5)

    def test_reject_floating_capacitors_multiple_states_or_unstable_damping(self):
        for variant in ("floating", "multiple", "constrained", "unstable"):
            x = fixture()
            if variant == "floating":
                x.add_capacitor("C2", "out", "pole", 1e-9)
            elif variant == "multiple":
                x.add_capacitor("C2", "out", "0", 1e-9)
            elif variant == "constrained":
                x.add_vcvs("E2", "pole", "0", "in", "0", 1.)
            else:
                x.add_vccs("G2", "0", "pole", "pole", "0", 1e-3)
            reason = {"floating": "grounded capacitor", "multiple": "grounded capacitor",
                      "constrained": "Algebraic MNA", "unstable": "damping"}[variant]
            with self.subTest(variant=variant), self.assertRaisesRegex(ValueError, reason):
                reduce_one_grounded_capacitor(x.build_mna(), "out")
        with self.assertRaisesRegex(ValueError, "pole"):
            reduce_one_grounded_capacitor(fixture(capacitor=1.).build_mna(), "out")
        with self.assertRaisesRegex(ValueError, "non-ground"):
            reduce_one_grounded_capacitor(fixture().build_mna(), "0")
        extra = fixture()
        extra.add_isource("I1", "0", "out", .001)
        with self.assertRaisesRegex(ValueError, "one independent voltage"):
            reduce_one_grounded_capacitor(extra.build_mna(), "out")


@unittest.skipUnless(COMPILER.is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ compiler required.")
class CompiledKernelTests(unittest.TestCase):
    def test_compiled_js_and_cpp_impulse_against_bilinear_ngspice(self):
        kernel = reduce_one_grounded_capacitor(fixture().build_mna(), "out")
        source = kernel.source()
        stimulus = np.zeros(SAMPLES)
        stimulus[0] = 1.
        js, _ = render_filter(source, stimulus)
        np.testing.assert_allclose(js, analytic_samples(stimulus), atol=1e-10, rtol=0)
        mapped = FS / np.pi * np.tan(np.pi * HZ / FS)
        native_spice = np.array(ac_responses({"owned": DECK}, mapped)["owned"])
        basis = np.exp(-2j*np.pi*HZ[:, None]*np.arange(SAMPLES)/FS)
        np.testing.assert_allclose(basis @ js, native_spice, atol=2e-8, rtol=1e-7)
        wrong, _ = render_filter(reduce_one_grounded_capacitor(
            fixture(gm=.0004).build_mna(), "out"
        ).source(), stimulus)
        self.assertGreater(np.max(abs(basis @ wrong-native_spice)), .1)

        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "Circuit.vult").write_text(source)
            subprocess.run([str(COMPILER), "-samplerate", "48000", "-ccode", "-o",
                            "circuit", "Circuit.vult"], cwd=folder, check=True, timeout=20)
            (folder / "probe.cpp").write_text(r"""
#include <cstdio>
#include <cmath>
#include "circuit.h"
int main() {
  Circuit__ctx_type_0 ctx{};
  for (int i = 0; i < 8192; ++i) {
    float y = Circuit_filter_sample(ctx, i==0 ? 1.f : 0.f, 1.f);
    if (!std::isfinite(y)) return 1;
    std::printf("%.10g\n", y);
  }
}
""")
            subprocess.run(["c++", "-O2", "-std=c++17", "-ffp-contract=off",
                            "-I", str(ROOT / "plugins"), "circuit.cpp", "probe.cpp",
                            "-o", "probe"], cwd=folder, check=True, timeout=20)
            cpp = np.fromstring(subprocess.check_output(["./probe"], cwd=folder, text=True,
                                                         timeout=10), sep=" ")
        self.assertEqual(cpp.shape, js.shape)
        np.testing.assert_allclose(cpp, js, atol=1e-7, rtol=0)
        np.testing.assert_allclose(basis @ cpp, native_spice, atol=2e-6, rtol=1e-6)
        self.assertLess(abs(cpp[-1]), 1e-12)
