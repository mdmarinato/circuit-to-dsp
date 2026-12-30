"""Retain oriented floating-capacitor states through reduction and Vult."""

from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from circuit2vult.automatic import convert
from circuit2vult.vultgen.linear import LinearCircuitToVult
from circuit2vult.vultgen.linear_kernel import (
    OnePoleKernel, reduce_independent_capacitors,
)
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import ac_responses

ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "node_modules/.bin/vultc"
FS = 48000
HZ = np.array([20., 100., 500., 1000., 4000., 12000., 20000.])
N = 8192
HP = """.netlist
C1 in out 47n
R1 out 0 10k
.end"""
LADDER = """.netlist
C1 in middle 47n
C2 middle out 68n
R1 middle 0 10k
R2 out 0 20k
.end"""


def highpass():
    x = LinearCircuitToVult()
    x.add_vsource("VIN", "in", "0")
    x.add_capacitor("C1", "in", "out", 47e-9)
    x.add_resistor("R1", "out", "0", 10000.)
    return x


def ladder(reverse=False, swap=False):
    x = LinearCircuitToVult()
    x.add_vsource("VIN", "in", "0")
    p, n = ("middle", "in") if reverse else ("in", "middle")
    c1, c2 = (68e-9, 47e-9) if swap else (47e-9, 68e-9)
    x.add_capacitor("C1", p, n, c1)
    x.add_capacitor("C2", "middle", "out", c2)
    x.add_resistor("R1", "middle", "0", 10000.)
    x.add_resistor("R2", "out", "0", 20000.)
    return x


def response(kernel, f):
    z = np.exp(-2j*np.pi*f/FS)
    if isinstance(kernel, OnePoleKernel):
        return kernel.observe*kernel.drive*(1+z)/(1-kernel.pole*z)+kernel.direct
    states = np.linalg.solve(np.eye(2)-z*np.asarray(kernel.transition),
                             np.asarray(kernel.drive)*(1+z))
    return np.asarray(kernel.observe)@states+kernel.direct


def sample_probes(model):
    kernels = [reduce_independent_capacitors(model, n, probe=p) for n,p in
               (("middle","node"), ("out","node"), ("C1","capacitor"), ("C2","capacitor"))]
    return np.array([[response(k,f) for k in kernels] for f in HZ])


def analog_hz():
    return FS/np.pi*np.tan(np.pi*HZ/FS)


class BranchStateTests(unittest.TestCase):
    def test_single_floating_capacitor_retains_voltage_drop_and_highpass_output(self):
        model = highpass().build_mna()
        out, cap = (reduce_independent_capacitors(model, n, probe=p) for n,p in
                    (("out","node"), ("C1","capacitor")))
        hz = analog_hz()
        s = 2j*np.pi*hz
        expected = s*10000*47e-9/(1+s*10000*47e-9)
        native = np.array(ac_responses({"owned": HP}, hz)["owned"])
        actual = np.array([response(out,f) for f in HZ])
        drop = np.array([response(cap,f) for f in HZ])
        np.testing.assert_allclose(actual, expected, atol=1e-12, rtol=0)
        np.testing.assert_allclose(actual, native, atol=2e-8, rtol=1e-7)
        np.testing.assert_allclose(actual+drop, 1., atol=1e-12, rtol=0)

    def test_two_floating_states_and_orientation_against_ngspice_and_kcl(self):
        s = 2j*np.pi*analog_hz()
        y1, y2 = s*47e-9, s*68e-9
        a, d = 1/10000+y1+y2, 1/20000+y2
        det = a*d-y2*y2
        middle, out = y1*d/det, y1*y2/det
        expected = np.column_stack((middle, out, 1-middle, middle-out))
        actual = sample_probes(ladder().build_mna())
        native = np.array(ac_responses({"owned": LADDER}, analog_hz(),
                                       probes=("middle","out"))["owned"])
        np.testing.assert_allclose(actual, expected, atol=1e-12, rtol=1e-12)
        np.testing.assert_allclose(actual[:, :2], native, atol=2e-8, rtol=1e-7)
        reversed_values = sample_probes(ladder(reverse=True).build_mna())
        np.testing.assert_allclose(reversed_values, actual*[1,1,-1,1], atol=1e-12, rtol=0.)
        wrong = sample_probes(ladder(swap=True).build_mna())
        self.assertGreater(np.max(abs(wrong-expected)), .02)

    def test_redundant_capacitor_and_inconsistent_evidence_fail_closed(self):
        x = highpass()
        x.add_capacitor("C2", "out", "in", 1e-9)
        with self.assertRaisesRegex(ValueError, "dependent or redundant"):
            reduce_independent_capacitors(x.build_mna(), "out")
        model = highpass().build_mna()
        model.C[0,0] *= 2
        with self.assertRaisesRegex(ValueError, "evidence"):
            reduce_independent_capacitors(model, "out")
        x = highpass()
        x.add_vcvs("E1", "out", "0", "in", "0", 1.)
        with self.assertRaisesRegex(ValueError, "Algebraic"):
            reduce_independent_capacitors(x.build_mna(), "out")
        with self.assertRaisesRegex(ValueError, "Unknown capacitor"):
            reduce_independent_capacitors(highpass().build_mna(), "C9", probe="capacitor")


@unittest.skipUnless(COMPILER.is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ compiler required.")
class CompiledBranchStateTests(unittest.TestCase):
    def test_floating_branch_kernels_match_checked_cli_and_native_float(self):
        u = np.zeros(N); u[0] = 1.
        basis = np.exp(-2j*np.pi*HZ[:,None]*np.arange(N)/FS)
        for netlist, model in ((HP, highpass().build_mna()), (LADDER, ladder().build_mna())):
            with self.subTest(netlist=netlist), TemporaryDirectory() as tmp:
                folder = Path(tmp)
                path, dest = folder/"owned.cir", folder/"export"
                path.write_text(netlist)
                report = convert(path, dest)
                self.assertEqual(report["status"], "passed")
                product, _ = render_filter((dest/"Circuit.vult").read_text(), u)
                kernel = reduce_independent_capacitors(model, "out")
                js, _ = render_filter(kernel.source(), u)
                native = np.array(ac_responses({"owned": netlist}, analog_hz())["owned"])
                np.testing.assert_allclose(product, js, atol=1e-10, rtol=0)
                np.testing.assert_allclose(basis@js, native, atol=2e-8, rtol=1e-7)
                (folder/"Circuit.vult").write_text(kernel.source())
                subprocess.run([str(COMPILER),"-samplerate",str(FS),"-ccode","-o",
                                "circuit","Circuit.vult"], cwd=folder,check=True,timeout=20)
                (folder/"probe.cpp").write_text(r"""
#include <cstdio>
#include <cmath>
#include "circuit.h"
int main() {
  Circuit__ctx_type_0 ctx{};
  for (int i=0; i<8192; ++i) {
    float y = Circuit_filter_sample(ctx,i==0 ? 1.f : 0.f,1.f);
    if (!std::isfinite(y)) return 1;
    std::printf("%.10g\n", y);
  }
}
""")
                subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off",
                                "-I", str(ROOT/"plugins"), "circuit.cpp", "probe.cpp", "-o","probe"],
                               cwd=folder,check=True,timeout=20)
                cpp = np.fromstring(subprocess.check_output(["./probe"],cwd=folder,text=True,
                                                             timeout=10),sep=" ")
                self.assertEqual(cpp.shape, js.shape)
                np.testing.assert_allclose(cpp, js, atol=1e-7, rtol=0)
                np.testing.assert_allclose(basis@cpp, native, atol=2e-6, rtol=1e-6)
