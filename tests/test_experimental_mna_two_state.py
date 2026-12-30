"""Check coupled grounded-state reduction and actual Vult targets."""

from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from circuit2vult.vultgen.linear import LinearCircuitToVult
from circuit2vult.vultgen.linear_kernel import (
    _guard_two_state_target, reduce_two_grounded_capacitors,
)
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import ac_responses

ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "node_modules/.bin/vultc"
FS = 48000
SAMPLES = 8192
HZ = np.array([20., 100., 500., 1000., 4000., 12000., 20000.])
DECK = """.netlist
R1 in ctrl 2k
R2 ctrl 0 6k
G1 0 polep in ctrl 0.0008
R3 polep 0 12k
C1 polep 0 47n
R4 poleq 0 8k
C2 poleq 0 68n
R5 polep poleq 3k
E1 out 0 poleq in 0.5
R6 out 0 10k
.end"""


def fixture(link=3000, swap_cap=False):
    x = LinearCircuitToVult()
    x.add_vsource("VIN", "in", "0")
    x.add_resistor("R1", "in", "ctrl", 2000)
    x.add_resistor("R2", "ctrl", "0", 6000)
    x.add_vccs("G1", "0", "polep", "in", "ctrl", .0008)
    x.add_resistor("R3", "polep", "0", 12000)
    x.add_resistor("R4", "poleq", "0", 8000)
    x.add_resistor("R5", "polep", "poleq", link)
    p, q = (68e-9, 47e-9) if swap_cap else (47e-9, 68e-9)
    x.add_capacitor("C1", "polep", "0", p)
    x.add_capacitor("C2", "poleq", "0", q)
    x.add_vcvs("E1", "out", "0", "poleq", "in", .5)
    x.add_resistor("R6", "out", "0", 10000)
    return x


def analytic(s):
    link = 1 / 3000
    yp, yq = 1/12000 + link + s*47e-9, 1/8000 + link + s*68e-9
    determinant = yp*yq - link**2
    p, q = .0002*yq/determinant, .0002*link/determinant
    return np.column_stack((p, q, .5*(q-1)))


def discrete(f, kernel):
    z = np.exp(-2j*np.pi*f/FS)
    v = np.linalg.solve(np.eye(2)-z*np.asarray(kernel.transition),
                        np.asarray(kernel.drive)*(1+z))
    return np.asarray(kernel.observe) @ v + kernel.direct


class TwoStateReductionTests(unittest.TestCase):
    def test_all_voltage_probes_match_independent_kcl_and_ngspice(self):
        mapped = FS/np.pi*np.tan(np.pi*HZ/FS)
        expected = analytic(2j*np.pi*mapped)
        native = np.array(ac_responses({"owned": DECK}, mapped,
                                       probes=("polep", "poleq", "out"))["owned"])
        model = fixture().build_mna()
        kernels = [reduce_two_grounded_capacitors(model, node)
                   for node in ("polep", "poleq", "out")]
        actual = np.array([[discrete(f, k) for k in kernels] for f in HZ])
        np.testing.assert_allclose(actual, expected, atol=1e-12, rtol=1e-12)
        np.testing.assert_allclose(actual, native, atol=2e-8, rtol=1e-7)
        link = reduce_two_grounded_capacitors(fixture(link=30000).build_mna(), "out")
        self.assertGreater(np.max(np.abs([discrete(f, link)-native[i,2]
                                         for i,f in enumerate(HZ)])), .02)
        # The swapped capacitors largely cancel at the output. The same
        # 20 mV/V gate detects the wrong topology on the upstream probe.
        swapped = fixture(swap_cap=True).build_mna()
        upstream, output = (reduce_two_grounded_capacitors(swapped, node)
                            for node in ("polep", "out"))
        self.assertGreater(np.max(np.abs([discrete(f, upstream)-native[i,0]
                                         for i,f in enumerate(HZ)])), .02)
        self.assertLess(np.max(np.abs([discrete(f, output)-native[i,2]
                                      for i,f in enumerate(HZ)])), .02)

    def test_target_guard_rejects_sensitive_matrix_even_with_double_poles_inside(self):
        m = 10000.
        unstable_rectangle = np.array([[m+.8, -m], [m+.8-.9, .9-m]])
        self.assertLess(max(abs(np.linalg.eigvals(unstable_rectangle))), 1.)
        self.assertGreater(max(abs(np.linalg.eigvals(unstable_rectangle.astype(np.float32)))), 1.)
        with self.assertRaisesRegex(ValueError, "rounding"):
            _guard_two_state_target(unstable_rectangle)
        stable = np.array([[.4, .2], [.1, .5]])
        _guard_two_state_target(stable)

    def test_reject_dependent_state_unstable_damping_and_bad_inputs(self):
        x = fixture()
        x.add_vcvs("E2", "polep", "0", "in", "0", 1.)
        with self.assertRaisesRegex(ValueError, "Algebraic"):
            reduce_two_grounded_capacitors(x.build_mna(), "out")
        x = fixture()
        x.add_vccs("G2", "0", "polep", "polep", "0", .01)
        with self.assertRaisesRegex(ValueError, "damping"):
            reduce_two_grounded_capacitors(x.build_mna(), "out")
        x = fixture()
        x.add_capacitor("C3", "polep", "poleq", 1e-9)
        with self.assertRaisesRegex(ValueError, "grounded capacitor"):
            reduce_two_grounded_capacitors(x.build_mna(), "out")


@unittest.skipUnless(COMPILER.is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ compiler required.")
class CompiledTwoStateTests(unittest.TestCase):
    def test_compiled_js_and_native_float_against_analog_and_discrete_reference(self):
        kernel = reduce_two_grounded_capacitors(fixture().build_mna(), "out")
        u = np.zeros(SAMPLES)
        u[0] = 1.
        source = kernel.source()
        js, _ = render_filter(source, u)
        # Independent bilinear recurrence constructed directly from KCL.
        link = 1/3000
        g = np.array([[1/12000+link, -link], [-link, 1/8000+link]])
        cap = np.diag([47e-9, 68e-9])*FS
        a = np.linalg.solve(cap+g/2, cap-g/2)
        b = np.linalg.solve(cap+g/2, [.0001, 0.])
        state = np.zeros(2)
        expected, previous = [], 0.
        for value in u:
            state = a @ state + b*(value+previous)
            expected.append(.5*(state[1]-value))
            previous = value
        np.testing.assert_allclose(js, expected, atol=1e-10, rtol=0)
        mapped = FS/np.pi*np.tan(np.pi*HZ/FS)
        native = np.array(ac_responses({"owned": DECK}, mapped)["owned"])
        basis = np.exp(-2j*np.pi*HZ[:, None]*np.arange(SAMPLES)/FS)
        np.testing.assert_allclose(basis@js, native, atol=2e-8, rtol=1e-7)
        probe_native = np.array(ac_responses({"owned": DECK}, mapped,
                                             probes=("polep",))["owned"])[:,0]
        upstream, _ = render_filter(reduce_two_grounded_capacitors(
            fixture().build_mna(), "polep").source(), u)
        swapped, _ = render_filter(reduce_two_grounded_capacitors(
            fixture(swap_cap=True).build_mna(), "polep").source(), u)
        np.testing.assert_allclose(basis@upstream, probe_native, atol=2e-8, rtol=1e-7)
        self.assertGreater(np.max(abs(basis@swapped-probe_native)), .02)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/"Circuit.vult").write_text(source)
            subprocess.run([str(COMPILER), "-samplerate", str(FS), "-ccode", "-o",
                            "circuit", "Circuit.vult"], cwd=folder, check=True, timeout=20)
            (folder/"probe.cpp").write_text(r"""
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
                            "-I", str(ROOT/"plugins"), "circuit.cpp", "probe.cpp", "-o", "probe"],
                           cwd=folder, check=True, timeout=20)
            cpp = np.fromstring(subprocess.check_output(["./probe"], cwd=folder, text=True,
                                                         timeout=10), sep=" ")
        self.assertEqual(cpp.shape, js.shape)
        np.testing.assert_allclose(cpp, js, atol=1e-7, rtol=0)
        np.testing.assert_allclose(basis@cpp, native, atol=2e-6, rtol=1e-6)
        self.assertLess(abs(cpp[-1]), 1e-12)
