"""Authored current-source and controlled-voltage MNA references."""

import unittest

import numpy as np

from circuit2vult.vultgen.linear import LinearCircuitToVult
from scripts.spice_decks import ac_responses


HZ = np.array([20., 200., 1000., 4000., 12000., 20000.])
DECK = """.netlist
R1 in ctrl 1k
R2 ctrl 0 3k
E1 pos neg in ctrl 2
R3 pos 0 4k
C1 pos 0 33n
R4 neg 0 8k
C2 neg 0 68n
I1 0 neg AC 0.00012
.end"""


def fixture(reverse_current=False, reverse_control=False):
    circuit = LinearCircuitToVult()
    circuit.add_resistor("R1", "in", "ctrl", 1000)
    circuit.add_resistor("R2", "ctrl", "0", 3000)
    control = ("ctrl", "in") if reverse_control else ("in", "ctrl")
    circuit.add_vcvs("E1", "pos", "neg", *control, 2.)
    circuit.add_resistor("R3", "pos", "0", 4000)
    circuit.add_capacitor("C1", "pos", "0", 33e-9)
    circuit.add_resistor("R4", "neg", "0", 8000)
    circuit.add_capacitor("C2", "neg", "0", 68e-9)
    terminals = ("neg", "0") if reverse_current else ("0", "neg")
    circuit.add_isource("I1", *terminals, .00012)
    circuit.add_vsource("VIN", "in", "0")
    return circuit.build_mna()


def measured(model):
    states = np.array([
        np.linalg.solve(model.G + 2j * np.pi * f * model.C, model.B @ [1., .00012])
        for f in HZ
    ])
    return states[:, [model.node_map[n] - 1 for n in ("ctrl", "pos", "neg")]]


class ExperimentalControlledMnaTests(unittest.TestCase):
    def test_floating_output_differential_vcvs_and_current_against_ngspice(self):
        model = fixture()
        self.assertEqual(model.voltage_sources, ["VIN", "E1"])
        self.assertEqual(model.input_sources, ["VIN", "I1"])
        jw = 2j * np.pi * HZ
        yp = 1 / 4000 + jw * 33e-9
        yn = 1 / 8000 + jw * 68e-9
        # Independent supernode KCL and voltage difference.
        neg = (.00012 - yp * .5) / (yp + yn)
        expected = np.column_stack((np.full_like(jw, .75), neg + .5, neg))
        actual = measured(model)
        native = np.array(ac_responses(
            {"owned": DECK}, HZ, probes=("ctrl", "pos", "neg")
        )["owned"])
        np.testing.assert_allclose(actual, native, rtol=1e-7, atol=2e-8)
        np.testing.assert_allclose(actual, expected, rtol=1e-12, atol=1e-12)
        np.testing.assert_allclose(actual[:, 1] - actual[:, 2], .5, atol=1e-12, rtol=0)
        for wrong in (fixture(reverse_current=True), fixture(reverse_control=True)):
            self.assertGreater(np.max(abs(measured(wrong) - native)), .1)

    def test_current_only_sign_and_no_voltage_branches(self):
        circuit = LinearCircuitToVult()
        circuit.add_resistor("R1", "left", "0", 1000)
        circuit.add_resistor("R2", "right", "0", 2000)
        circuit.add_isource("I1", "left", "right", .001)
        model = circuit.build_mna()
        self.assertEqual(model.voltage_sources, [])
        self.assertEqual(model.input_sources, ["I1"])
        self.assertEqual(model.G.shape, (2, 2))
        np.testing.assert_allclose(np.linalg.solve(model.G, model.B @ [.001]), [-1., 2.])

    def test_grounded_vcvs_constraint_keeps_sign_and_branch_current(self):
        circuit = LinearCircuitToVult()
        circuit.add_vsource("VIN", "in", "0")
        circuit.add_vcvs("E1", "0", "out", "in", "0", 3.)
        circuit.add_resistor("R1", "out", "0", 1000)
        model = circuit.build_mna()
        np.testing.assert_allclose(
            np.linalg.solve(model.G, model.B @ [1.]), [1., -3., 0., -.003],
            rtol=1e-12, atol=1e-12
        )

    def test_source_names_are_unique_even_across_source_types(self):
        circuit = LinearCircuitToVult()
        circuit.add_vsource("same", "a", "0")
        circuit.add_isource("SAME", "a", "0", .001)
        with self.assertRaisesRegex(ValueError, "unique"):
            circuit.build_mna()
