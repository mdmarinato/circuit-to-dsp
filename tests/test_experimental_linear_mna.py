"""Independent checks of the experimental MNA voltage and G-source stamps."""

import unittest

import numpy as np

from circuit2vult.vultgen.linear import LinearCircuitToVult
from scripts.spice_decks import ac_responses


FREQUENCIES = np.array([20., 100., 500., 1000., 5000., 20000.])
G_M = 0.0008
DECK = """.netlist
R1 in control 2k
R2 control 0 6k
G1 neg pos in control 0.0008
R3 pos 0 12k
C1 pos 0 47n
R4 neg 0 8k
C2 neg 0 82n
.end"""


def ota(gm=G_M, reverse_control=False, omit_negative_cap=False, *, assembled=True):
    circuit = LinearCircuitToVult()
    circuit.add_resistor("R1", "in", "control", 2000)
    circuit.add_resistor("R2", "control", "0", 6000)
    control = ("control", "in") if reverse_control else ("in", "control")
    circuit.add_vccs("G1", "neg", "pos", *control, gm)
    circuit.add_resistor("R3", "pos", "0", 12000)
    circuit.add_capacitor("C1", "pos", "0", 47e-9)
    circuit.add_resistor("R4", "neg", "0", 8000)
    if not omit_negative_cap:
        circuit.add_capacitor("C2", "neg", "0", 82e-9)
    circuit.add_vsource("VIN", "in", "0")
    return circuit.build_mna() if assembled else circuit


def response(model, hz, voltages=(1.,)):
    return np.linalg.solve(model.G + 2j * np.pi * hz * model.C,
                           model.B @ voltages)


def probes(model, hz):
    states = np.array([response(model, f) for f in hz])
    return states[:, [model.node_map[n] - 1 for n in ("control", "pos", "neg")]]


class ExperimentalMnaTests(unittest.TestCase):
    def test_differential_g_source_against_analytic_and_ngspice(self):
        model = ota()
        jw = 2j * np.pi * FREQUENCIES
        analytic = np.column_stack((
            np.full_like(jw, .75),
            (G_M / 4) / (1 / 12000 + jw * 47e-9),
            -(G_M / 4) / (1 / 8000 + jw * 82e-9),
        ))
        actual = probes(model, FREQUENCIES)
        native = np.array(ac_responses(
            {"owned": DECK}, FREQUENCIES, probes=("control", "pos", "neg")
        )["owned"])
        np.testing.assert_allclose(actual, analytic, rtol=1e-12, atol=1e-12)
        np.testing.assert_allclose(actual, native, rtol=1e-7, atol=2e-8)
        for hz, expected in zip(FREQUENCIES, actual):
            state = response(model, hz)
            np.testing.assert_allclose(
                (model.G + 2j * np.pi * hz * model.C) @ state,
                model.B @ [1.], rtol=0., atol=1e-12
            )
            self.assertAlmostEqual(state[model.node_map["in"] - 1], 1.)
        for wrong in (ota(reverse_control=True), ota(gm=0.), ota(omit_negative_cap=True)):
            self.assertGreater(np.max(abs(probes(wrong, FREQUENCIES) - native)), .1)

    def test_trapezoidal_step_preserves_constraints_and_history(self):
        circuit = ota(assembled=False)
        model = circuit.build_mna()
        a, previous, b = circuit.discretize_trapezoidal(model)
        state = np.zeros(model.G.shape[0])
        old_input = 0.
        expected = [0., 0.]
        half_step = circuit.dt / 2
        for value in [1.] * 512 + [-.5] * 384 + [0.] * 1024:
            state = np.linalg.solve(a, previous @ state + b @ [value + old_input])
            for idx, (r, c, sign) in enumerate(((12000, 47e-9, 1), (8000, 82e-9, -1))):
                # Closed-form trapezoid recurrence for I=C*dV/dt+V/R.
                alpha = half_step / (r * c)
                expected[idx] = ((1 - alpha) * expected[idx]
                                 + sign * half_step * G_M / (4 * c) * (value + old_input)) / (1 + alpha)
            np.testing.assert_allclose(
                [state[model.node_map[node] - 1] for node in ("in", "control", "pos", "neg")],
                [value, .75 * value, *expected], atol=1e-12, rtol=0.
            )
            old_input = value
        self.assertLess(max(abs(v) for v in expected), 1e-12)

    def test_floating_source_and_ground_reversal_with_two_inputs(self):
        circuit = LinearCircuitToVult()
        circuit.add_resistor("R1", "a", "0", 2000)
        circuit.add_resistor("R2", "b", "0", 6000)
        circuit.add_resistor("R3", "c", "0", 1000)
        circuit.add_vsource("VD", "a", "b")
        circuit.add_vsource("VR", "0", "c")
        model = circuit.build_mna()
        result = response(model, 0., [2., .25])
        np.testing.assert_allclose(
            result, [.5, -1.5, -.25, -.00025, -.00025], atol=1e-12, rtol=0.
        )

    def test_unsupported_sources_and_duplicate_names_fail_closed(self):
        for add in (lambda x: x.add_isource("I1", "a", "0", .001),
                    lambda x: x.add_vcvs("E1", "a", "0", "b", "0", 2.)):
            circuit = LinearCircuitToVult()
            add(circuit)
            with self.assertRaises(NotImplementedError):
                circuit.build_mna()
        circuit = LinearCircuitToVult()
        circuit.add_vsource("VIN", "a", "0")
        circuit.add_vsource("VIN", "b", "0")
        with self.assertRaisesRegex(ValueError, "unique"):
            circuit.build_mna()
