"""Bridge a bounded MNA model to the existing checked finite-op-amp export."""

import math
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from circuit2dsp.opamp import DominantPole
from circuit2vult.automatic import convert
from circuit2vult.vultgen.linear import LinearCircuitToVult
from circuit2vult.vultgen.linear_kernel import reduce_two_grounded_capacitors
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import ac_responses


ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "node_modules/.bin/vultc"
FS = 48000
SAMPLES = 8192
HZ = np.array([20., 100., 500., 1000., 4000., 12000., 20000.])
GAIN = 1000.
GBW = 20000.
FILTER_R, FILTER_C = 10000., 10e-9
PRODUCT = """.netlist
R1 in filt 10k
C1 filt 0 10n
O1 out out filt
R2 out 0 10k
.end"""
# Independent reference description: one dominant open-loop pole at 20 Hz.
REFERENCE = """.netlist
R1 in filt 10k
C1 filt 0 10n
Eraw raw 0 filt out 1000
Rop raw pole 1000
Cop pole 0 7.957747154594767e-6
Ebuf out 0 pole 0 1
R2 out 0 10k
.end"""

INVERTING_PRODUCT = """.netlist
R1 in filt 10k
C1 filt 0 10n
R3 filt inv 10k
R4 out inv 22k
O1 out inv 0
R2 out 0 10k
.end"""
INVERTING_REFERENCE = """.netlist
R1 in filt 10k
C1 filt 0 10n
R3 filt inv 10k
R4 out inv 22k
Eraw raw 0 0 inv 1000
Rop raw pole 1000
Cop pole 0 7.957747154594767e-6
Ebuf out 0 pole 0 1
R2 out 0 10k
.end"""


def bench(gbw=GBW, positive=False, inverting=False):
    circuit = LinearCircuitToVult()
    circuit.add_vsource("VIN", "in", "0")
    circuit.add_resistor("R1", "in", "filt", FILTER_R)
    circuit.add_capacitor("C1", "filt", "0", FILTER_C)
    if inverting:
        circuit.add_resistor("Rin", "filt", "inv", 10000.)
        circuit.add_resistor("Rf", "out", "inv", 22000.)
        control = ("0", "inv")
    else:
        control = ("out", "filt") if positive else ("filt", "out")
    circuit.add_vcvs("Eraw", "raw", "0", *control, GAIN)
    circuit.add_resistor("Rop", "raw", "pole", 1000.)
    circuit.add_capacitor("Cop", "pole", "0", GAIN / (2*math.pi*1000*gbw))
    circuit.add_vcvs("Ebuf", "out", "0", "pole", "0", 1.)
    circuit.add_resistor("R2", "out", "0", 10000.)
    return circuit.build_mna()


def mapped_hz():
    return FS/math.pi*np.tan(math.pi*HZ/FS)


def response(kernel, frequency):
    z = np.exp(-2j*math.pi*frequency/FS)
    states = np.linalg.solve(np.eye(2)-z*np.asarray(kernel.transition),
                             np.asarray(kernel.drive)*(1+z))
    return np.asarray(kernel.observe)@states+kernel.direct


class FeedbackMnaTests(unittest.TestCase):
    def test_feedback_internal_nodes_against_closed_form_and_ngspice(self):
        s = 2j*math.pi*mapped_hz()
        filt = 1/(1+s*FILTER_R*FILTER_C)
        out = filt/(1+1/GAIN+s/(2*math.pi*GBW))
        expected = np.column_stack((filt, out, out))
        model = bench()
        nodes = ("filt", "pole", "out")
        kernels = [reduce_two_grounded_capacitors(model, node) for node in nodes]
        actual = np.array([[response(k, f) for k in kernels] for f in HZ])
        native = np.array(ac_responses({"owned": REFERENCE}, mapped_hz(), probes=nodes)["owned"])
        np.testing.assert_allclose(actual, expected, atol=1e-12, rtol=1e-12)
        np.testing.assert_allclose(actual, native, atol=2e-8, rtol=1e-7)
        wrong = reduce_two_grounded_capacitors(bench(gbw=GBW/10), "out")
        self.assertGreater(np.max(np.abs([response(wrong, f)-out[i]
                                          for i,f in enumerate(HZ)])), .05)

    def test_loaded_inverting_feedback_preserves_the_upstream_and_summing_nodes(self):
        s = 2j*math.pi*mapped_hz()
        a = GAIN/(1+s/(2*math.pi*GBW/GAIN))
        inv_over_filt = 1/(1+(10000/22000)*(1+a))
        filt = 1/(1+FILTER_R*s*FILTER_C+(FILTER_R/10000)*(1-inv_over_filt))
        inv = filt*inv_over_filt
        out = -a*inv
        expected = np.column_stack((filt, inv, out))
        nodes = ("filt", "inv", "out")
        model = bench(inverting=True)
        kernels = [reduce_two_grounded_capacitors(model, node) for node in nodes]
        actual = np.array([[response(k,f) for k in kernels] for f in HZ])
        native = np.array(ac_responses({"owned": INVERTING_REFERENCE}, mapped_hz(),
                                       probes=nodes)["owned"])
        np.testing.assert_allclose(actual, expected, atol=1e-12, rtol=1e-12)
        np.testing.assert_allclose(actual, native, atol=2e-8, rtol=1e-7)
        # Wrong reference: the upstream RC is treated as unloaded.
        unloaded = 1/(1+FILTER_R*s*FILTER_C)
        self.assertGreater(np.max(abs(unloaded-native[:,0])), .2)

    def test_positive_feedback_cannot_become_a_kernel(self):
        with self.assertRaisesRegex(ValueError, "damping"):
            reduce_two_grounded_capacitors(bench(positive=True), "out")


@unittest.skipUnless(COMPILER.is_file() and shutil.which("node"), "Pinned Vult and Node required.")
class FeedbackProductTests(unittest.TestCase):
    def test_checked_cli_export_matches_experimental_compiled_kernel(self):
        for netlist, reference, inverting in (
            (PRODUCT, REFERENCE, False), (INVERTING_PRODUCT, INVERTING_REFERENCE, True)
        ):
            with self.subTest(inverting=inverting), TemporaryDirectory() as tmp:
                path, destination = Path(tmp)/"owned.cir", Path(tmp)/"export"
                path.write_text(netlist)
                report = convert(path, destination, opamp=DominantPole(GAIN, GBW))
                self.assertEqual(report["status"], "passed")
                product_source = (destination/"Circuit.vult").read_text()
                self.assertIn("Single-pole feedback", product_source)
                impulse = np.zeros(SAMPLES)
                impulse[0] = 1.
                reduced = reduce_two_grounded_capacitors(bench(inverting=inverting), "out")
                experimental, _ = render_filter(reduced.source(), impulse)
                product, _ = render_filter(product_source, impulse)
                np.testing.assert_allclose(product, experimental, atol=1e-10, rtol=0.)
                basis = np.exp(-2j*math.pi*HZ[:,None]*np.arange(SAMPLES)/FS)
                native = np.array(ac_responses({"owned": reference}, mapped_hz())["owned"])
                np.testing.assert_allclose(basis@product, native, atol=2e-8, rtol=1e-7)
                self.assertTrue((destination/"reference.sp").is_file())
