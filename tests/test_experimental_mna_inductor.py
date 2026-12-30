"""Oriented inductor-current storage: independent equations and compiled parity."""

from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from circuit2dsp.kicad_spice import read_uploaded_netlist
from circuit2vult.automatic import convert
from circuit2vult.vultgen.linear import LinearCircuitToVult
from circuit2vult.vultgen.linear_kernel import (
    OnePoleKernel, reduce_independent_capacitors, reduce_independent_storage,
)
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import ac_responses

ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "node_modules/.bin/vultc"
FS = 48000
HZ = np.array([20., 100., 500., 1000., 4000., 12000., 20000.])
MAPPED = FS/np.pi*np.tan(np.pi*HZ/FS)
S = 2j*np.pi*MAPPED
N = 8192
CASES = ("loaded_rl", "series_rlc", "series_rlc_band_pass",
         "series_rlc_high_pass", "parallel_resonator")


def deck(name):
    return (ROOT / "examples" / (name+".cir")).read_text()


def model(name, *, reverse=False, multiplier=1.):
    graph = read_uploaded_netlist(deck(name).encode())
    x = LinearCircuitToVult()
    x.add_vsource("VIN", "in", "0")
    for part in graph["components"]:
        a,b = (pin["node"] for pin in part["pins"])
        value = part["value"]
        if part["kind"] == "l":
            if reverse:
                a,b = b,a
            x.add_inductor(part["id"],a,b,value*multiplier)
        elif part["kind"] == "r":
            x.add_resistor(part["id"],a,b,value)
        else:
            x.add_capacitor(part["id"],a,b,value)
    return x.build_mna()


def response(kernel):
    result = []
    for f in HZ:
        z = np.exp(-2j*np.pi*f/FS)
        if isinstance(kernel, OnePoleKernel):
            value = kernel.observe*kernel.drive*(1+z)/(1-kernel.pole*z)+kernel.direct
        else:
            states = np.linalg.solve(np.eye(2)-z*np.asarray(kernel.transition),
                                     np.asarray(kernel.drive)*(1+z))
            value = np.asarray(kernel.observe)@states+kernel.direct
        result.append(value)
    return np.array(result)


def analytic(name):
    if name == "loaded_rl":
        i = 1/(147+S*.01)
        return {"out":100*i, "a":1-47*i, "l1":i}
    if name == "parallel_resonator":
        out = 1/(1+1000*(S*100e-9+1/(S*.01)))
        return {"out":out, "l1":out/(S*.01), "c1":out}
    i = 1/(300+S*.1+1/(S*100e-9))
    rc, rl, rr = i/(S*100e-9), S*.1*i, 300*i
    if name == "series_rlc":
        out, a = rc, 1-rr
    elif name == "series_rlc_band_pass":
        out, a = rr, 1-rl
    else:
        out, a = rl, 1-rr
    return {"out":out, "a":a, "l1":i, "c1":rc}


class InductorTests(unittest.TestCase):
    def test_voltage_and_current_probes_match_closed_form_and_ngspice(self):
        for name in CASES:
            with self.subTest(name=name):
                m = model(name)
                expected = analytic(name)
                nodes = tuple(n for n in expected if n not in {"l1", "c1"})
                native = np.array(ac_responses({"fixture":deck(name)}, MAPPED,
                                               probes=nodes,current_probes=("l1",))["fixture"])
                for index, n in enumerate(nodes):
                    actual = response(reduce_independent_storage(m,n))
                    np.testing.assert_allclose(actual, expected[n], atol=1e-12, rtol=1e-10)
                    np.testing.assert_allclose(actual, native[:,index], atol=2e-8, rtol=1e-7)
                current = response(reduce_independent_storage(m,"l1",probe="inductor"))
                np.testing.assert_allclose(current, expected["l1"], atol=1e-12, rtol=1e-10)
                np.testing.assert_allclose(current, native[:,len(nodes)], atol=2e-10, rtol=1e-7)
                # Inferred independently from the measured node voltages and the
                # corresponding series resistor or the inductor impedance.
                node = {n:native[:,index] for index,n in enumerate(nodes)}
                if name == "loaded_rl":
                    reference_i = (1-node["a"])/47
                elif name == "series_rlc_band_pass":
                    reference_i = node["out"]/300
                elif name == "parallel_resonator":
                    reference_i = node["out"]/(S*.01)
                else:
                    reference_i = (1-node["a"])/300
                np.testing.assert_allclose(current, reference_i, atol=2e-10, rtol=1e-7)
                if "c1" in expected:
                    voltage = response(reduce_independent_storage(m,"c1",probe="capacitor"))
                    np.testing.assert_allclose(voltage, expected["c1"], atol=1e-12, rtol=1e-10)

    def test_orientation_and_value_mutation(self):
        for name in ("loaded_rl","series_rlc","parallel_resonator"):
            m,rev,bad = model(name),model(name,reverse=True),model(name,multiplier=2.)
            nominal = response(reduce_independent_storage(m,"out"))
            np.testing.assert_allclose(response(reduce_independent_storage(rev,"out")),
                                       nominal, atol=1e-12, rtol=1e-10)
            np.testing.assert_allclose(response(reduce_independent_storage(rev,"l1",probe="inductor")),
                                       -response(reduce_independent_storage(m,"l1",probe="inductor")),
                                       atol=1e-12, rtol=1e-10)
            self.assertGreater(np.max(abs(response(reduce_independent_storage(bad,"out"))-nominal)),.01)

    def test_invalid_model_and_undamped_storage_fail_closed(self):
        x = LinearCircuitToVult()
        for bad in (0.,-1.,float("nan"),float("inf")):
            with self.assertRaises(ValueError):
                x.add_inductor("L1","in","out",bad)
        with self.assertRaises(ValueError):
            x.add_inductor("L1","in","in",.1)
        m = model("series_rlc")
        with self.assertRaisesRegex(ValueError,"capacitor-only"):
            reduce_independent_capacitors(m,"out")
        m.G[m.inductor_branches[0].row,0] += 1.
        with self.assertRaisesRegex(ValueError,"orientation evidence"):
            reduce_independent_storage(m,"out")
        m = model("series_rlc")
        m.C[m.inductor_branches[0].row,m.inductor_branches[0].row] *= 2
        with self.assertRaisesRegex(ValueError,"storage matrix"):
            reduce_independent_storage(m,"out")
        x.add_vsource("VIN","in","0")
        x.add_inductor("L1","in","out",.1)
        x.add_capacitor("C1","out","0",100e-9)
        with self.assertRaisesRegex(ValueError,"damping"):
            reduce_independent_storage(x.build_mna(),"out")


@unittest.skipUnless(COMPILER.is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ compiler required.")
class CompiledInductorTests(unittest.TestCase):
    def test_checked_cli_and_native_float_match_experimental_storage(self):
        u = np.zeros(N); u[0] = 1.
        basis = np.exp(-2j*np.pi*HZ[:,None]*np.arange(N)/FS)
        for name in CASES:
            with self.subTest(name=name), TemporaryDirectory() as tmp:
                folder=Path(tmp)
                path,dest=folder/"owned.cir",folder/"export"
                path.write_text(deck(name))
                report=convert(path,dest)
                self.assertEqual(report["status"],"passed")
                product,_=render_filter((dest/"Circuit.vult").read_text(),u)
                kernel=reduce_independent_storage(model(name),"out")
                js,_=render_filter(kernel.source(),u)
                native=np.array(ac_responses({"fixture":deck(name)},MAPPED)["fixture"])
                np.testing.assert_allclose(product,js,atol=1e-10,rtol=0.)
                np.testing.assert_allclose(basis@js,native,atol=2e-8,rtol=1e-7)
                (folder/"Circuit.vult").write_text(kernel.source())
                subprocess.run([str(COMPILER),"-samplerate",str(FS),"-ccode","-o",
                                "circuit","Circuit.vult"],cwd=folder,check=True,timeout=20)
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
                                "-I",str(ROOT/"plugins"),"circuit.cpp","probe.cpp","-o","probe"],
                               cwd=folder,check=True,timeout=20)
                cpp=np.fromstring(subprocess.check_output(["./probe"],cwd=folder,text=True,
                                                            timeout=10),sep=" ")
                self.assertEqual(cpp.shape,js.shape)
                np.testing.assert_allclose(cpp,js,atol=1e-7,rtol=0)
                np.testing.assert_allclose(basis@cpp,native,atol=2e-6,rtol=1e-6)
