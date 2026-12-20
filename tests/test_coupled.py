"""Independent node checks for the offline solver and its failure paths."""

from pathlib import Path
from unittest import TestCase

import numpy as np

from circuit2dsp.circuit_graph import parse_text_netlist, to_netlist
from circuit2dsp.converter import analyze_netlist
from circuit2dsp.coupled import ConvergenceError, CoupledSolver
from circuit2vult.validate import diode_stimuli, transient_metrics
from scripts.compare_coupled import compare, render
from scripts.spice_decks import diode_probes


ROOT = Path(__file__).resolve().parents[1]
BRIDGE = (ROOT / "fixtures/solver/floating_bridge.cir").read_bytes()
LADDER = (ROOT / "examples/diode_bridge_ladder.cir").read_text()


class CoupledTests(TestCase):
    def test_offline_probe_gates(self):
        for raw, interior, count in (
            (BRIDGE, ["b"], 3),
            (LADDER.encode(), [], 2),
            ((ROOT / "examples/diode_ac_coupled.cir").read_bytes(), ["a"], 1),
        ):
            with self.subTest(ports=count):
                result = compare(raw)
                self.assertEqual(len(result["ports"]), count)
                self.assertEqual(result["eliminated_nodes"], interior)
                nodes = set(result["graph"]["nodes"]) - {"in", "0"}
                self.assertEqual(set(result["dc"]["peak_error_v"]), nodes)
                self.assertTrue(result["dc"]["passed"], result["dc"])
                self.assertEqual(len(result["runs"]), 6)
                for run in result["runs"]:
                    self.assertEqual(set(run["probes"]), nodes)
                    self.assertTrue(run["passed"], run)
                self.assertTrue(result["passed"])
        with self.assertRaisesRegex(ValueError, "grounded"):
            analyze_netlist(BRIDGE)

    def test_grounding_the_bridge_in_the_candidate_fails(self):
        signal = diode_stimuli()["sine_burst"]
        deck = to_netlist(parse_text_netlist(LADDER))
        _, _, expected = diode_probes(deck, signal, 48000, ("a", "out"), sweep=False)
        bad = CoupledSolver(parse_text_netlist(LADDER.replace("C1 a out", "C1 a 0")))
        actual, _ = render(bad, signal)
        metrics = transient_metrics(expected["out"], actual["out"], signal)
        self.assertFalse(metrics["passed"])
        self.assertGreater(metrics["peak_error_v"], .5)

    def test_capacitor_polarity_and_reordered_passive_interior(self):
        graph = parse_text_netlist(BRIDGE.decode())
        other = parse_text_netlist(BRIDGE.decode().replace("C1 a b", "C1 b a"))
        other["components"].reverse()
        signal = [0., 1., -.7, .25, 0.]
        a, _ = render(CoupledSolver(graph), signal)
        b, _ = render(CoupledSolver(other), signal)
        for node in a:
            np.testing.assert_allclose(a[node], b[node], atol=1e-10, rtol=0)

    def test_failed_update_does_not_commit(self):
        solver = CoupledSolver(parse_text_netlist(BRIDGE.decode()))
        solver.step(.5)
        history, previous = solver.history.copy(), solver.previous.copy()
        with self.assertRaises(ConvergenceError):
            solver.step(-1., max_updates=0)
        for x in (np.nan, np.inf, 1.01):
            with self.assertRaises(ValueError):
                solver.step(x)
        np.testing.assert_array_equal(history, solver.history)
        np.testing.assert_array_equal(previous, solver.previous)
        fresh = CoupledSolver(parse_text_netlist(BRIDGE.decode()))
        fresh.step(.5)
        self.assertEqual(solver.step(-1.), fresh.step(-1.))

    def test_reject_disconnected_and_unsupported_inputs(self):
        for text in ("R1 in a 1k\nD1 a 0 DSI\nR2 out 0 1k\nC1 out 0 10n",
                     "R1 in out 10k\nD1 out 0 UNKNOWN",
                     "R1 in out 10k\nD1 out 0 DSI\nL1 out 0 1m",
                     "R1 in out 10k\nD1 out 0 DSI\nR2 in tail 2k",
                     "R1 in out 1k\nD1 out 0 DSI\n.control"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                compare(text.encode())
