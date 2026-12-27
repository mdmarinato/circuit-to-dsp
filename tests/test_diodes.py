"""Check model selection, port orientation and measured nonlinear responses."""

from pathlib import Path
from unittest import TestCase

from circuit2dsp.converter import analyze_netlist
from circuit2vult.validate import compare_filter


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class DiodeTests(TestCase):
    def test_dc_and_audio_against_ngspice(self):
        for name in ("diode_clipper", "diode_bridge_arm"):
            with self.subTest(name=name):
                net = (EXAMPLES / (name + ".cir")).read_text()
                result = compare_filter(name, net)
                self.assertEqual(result.teste, "dc_tran")
                self.assertTrue(result.passou, result.detalhes)
                low, high = result.detalhes["output_range_v"]
                if name == "diode_clipper":
                    self.assertAlmostEqual(low, -high, places=6)
                    self.assertTrue(0.4 < high < 0.5)
                else:
                    self.assertGreater(high, abs(low) + 0.2)

    def test_reversing_a_diode_fails_the_reference(self):
        net = (EXAMPLES / "diode_bridge_arm.cir").read_text()
        reversed_source = analyze_netlist(net.replace("D1 a out", "D1 out a").encode())["source"]
        result = compare_filter("reversed", net, reversed_source)
        self.assertFalse(result.passou)
        self.assertGreater(result.detalhes["max_audio_error_v"], 0.2)
        self.assertGreater(result.detalhes["max_dc_error_v"], 0.2)

    def test_different_junctions_on_the_same_port(self):
        net = "R1 in out 10k\nD1 out 0 DSI\nD2 0 out DSCHOTTKY"
        self.assertTrue(compare_filter("mixed", net).passou)

    def test_reject_unknown_models_multiple_ports_and_unmodeled_dynamics(self):
        net = "R1 in out 1k\nD1 out 0 DSI\n"
        with self.assertRaises(ValueError):
            analyze_netlist((".model DSI D(IS=3e-6)\n.netlist\n" + net + ".end").encode())
        for addition in ("D2 in out DSI", "D2 0 out 1N4148", "L1 out 0 100m",
                         ".model DSI D(IS=3e-6)", "R2 out 0 10meg"):
            with self.subTest(addition=addition), self.assertRaises(ValueError):
                analyze_netlist((net + addition).encode())

    def test_diode_capacitor_history_obeys_kirchhoff(self):
        from circuit2vult.validate import render_filter
        import numpy as np
        net = "R1 in out 1k\nC1 out 0 10n\nD1 out 0 DGE"
        model = analyze_netlist(net.encode())
        signal = np.repeat([0., .8, 0., -.8, .4], 32)
        samples, _ = render_filter(model["source"], signal)
        self.assertEqual(len(samples), len(signal))
        self.assertGreater(samples[64], 0)
        g, history = 96000 * 1e-8, 0
        for x, v in zip(signal, samples):
            current = 2e-6 * np.expm1(v/(1.3 * 8.617333262145e-5 * 300.15))
            self.assertAlmostEqual((x-v)/1000, current + g*v - history, delta=1e-9)
            history = 2*g*v - history
        # Current balance at a sample is distinct from continuous-time agreement.
        result = compare_filter("dynamic", net)
        self.assertFalse(result.passou)
        self.assertFalse(result.detalhes["runs"]["sine_burst"]["passed"])
        self.assertTrue(result.detalhes["runs"]["bipolar_ramp"]["passed"])

    def test_zero_state_transients_and_release(self):
        for name in ("diode_rc_clipper", "diode_ac_coupled"):
            with self.subTest(name=name):
                deck = (EXAMPLES / (name + ".cir")).read_text()
                result = compare_filter(name, deck)
                self.assertTrue(result.passou, result.detalhes)
                self.assertEqual(result.teste, "tran")
                report = result.detalhes
                self.assertNotIn("dc_points", report)
                self.assertEqual(report["input_reconstruction"], "linear_pwl")
                self.assertEqual(report["reference_origin"], "ngspice_same_normalized_netlist")
                self.assertEqual(report["zoh_validation"], "not_run")
                self.assertEqual(set(report["runs"]), {"sine_burst", "bipolar_ramp"})
                self.assertEqual(report["samples_per_run"] - report["release_start_sample"], 96)
                for row in report["runs"].values():
                    self.assertLessEqual(row["peak_error_v"], 0.005)
                    self.assertLessEqual(row["rms_error_v"], 0.001)
                    self.assertLessEqual(row["relative_rms_error"], 0.01)
                    self.assertLessEqual(row["release_peak_error_v"], row["peak_error_v"])

    def test_swapped_capacitance_and_missing_history_fail(self):
        net = (EXAMPLES / "diode_rc_clipper.cir").read_bytes()
        for changed in (net.replace(b"47n", b"100n"), net.replace(b"C1 out 0 47n", b"")):
            with self.subTest(model=changed):
                wrong = analyze_netlist(changed)["source"]
                result = compare_filter("mutated", net.decode(), wrong)
                self.assertFalse(result.passou)
                self.assertGreater(result.max_diff, 0.05)

    def test_two_grounded_ports_against_ngspice(self):
        net = "R1 in a 1k\nR2 a out 2k\nR3 out 0 47k\nD1 a 0 DSI\nD2 0 out DSCHOTTKY"
        for variant in (net, net + "\nD3 out 0 DRED\nD4 0 a DSI"):
            with self.subTest(net=variant):
                result = compare_filter("ladder", variant)
                self.assertTrue(result.passou, result.detalhes)
        for extra in ("C1 in out 1n", "C1 0 in 1n", "R4 in out 1k", "D3 a out DSI", "D3 0 a DGE"):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                analyze_netlist((net + "\n" + extra).encode())

    def test_input_coupled_ladder_against_ngspice(self):
        net = ("R2 a out 4k7\nR3 out 0 47k\nD1 a 0 DSI\nD2 0 out DSCHOTTKY\n"
               "C1 in a 220n\nC2 out 0 47n")
        # With both diodes forward on positive swings, the negative excursion
        # can exceed the input and stored voltage magnitudes individually.
        offset = net.replace("220n", "47n").replace("0 out DSCHOTTKY", "out 0 DSCHOTTKY")
        for deck in (net, net + "\nR1 in a 2k2", offset, offset.replace("in a 47n", "a in 47n")):
            with self.subTest(net=deck):
                result = compare_filter("input coupling", deck)
                self.assertEqual(result.teste, "tran")
                self.assertTrue(result.passou, result.detalhes)

        wrong = analyze_netlist(net.replace("220n", "22n").encode())["source"]
        mismatch = compare_filter("wrong input capacitor", net, wrong)
        self.assertFalse(mismatch.passou)
        self.assertGreater(mismatch.max_diff, 0.1)

        bridge = compare_filter("input and bridge", net.replace("out 0 47n", "a out 47n"))
        self.assertFalse(bridge.passou)
        self.assertGreater(bridge.detalhes["runs"]["sine_burst"]["rms_error_v"], 0.001)

    def test_bridge_history_tracks_the_voltage_difference(self):
        net = (EXAMPLES / "diode_bridge_ladder.cir").read_text()
        reversed_bridge = net.replace("a out 100n", "out a 100n")
        for deck in (net, reversed_bridge, net.replace(" a ", " z "),
                     net.replace("R2 a out 4k7", ""), net.replace("C2 out 0 47n", "")):
            with self.subTest(net=deck):
                result = compare_filter("bridge", deck)
                self.assertEqual(result.teste, "tran")
                self.assertTrue(result.passou, result.detalhes)
        grounded = analyze_netlist(net.replace("a out 100n", "a 0 100n").encode())["source"]
        self.assertFalse(compare_filter("grounded by mistake", net, grounded).passou)

    def test_reject_undamped_ladder_states(self):
        net = (EXAMPLES / "diode_bridge_ladder.cir").read_text()
        for deck in (net.replace("R2 a out 4k7", "").replace("R3 out 0 47k", ""),
                     net.replace(".end", "C3 a 0 47n\n.end")):
            with self.subTest(net=deck), self.assertRaises(ValueError):
                analyze_netlist(deck.encode())

    def test_grounded_ladder_history_and_polarity(self):
        net = (EXAMPLES / "diode_rc_ladder.cir").read_text()
        reversed_caps = net.replace("a 0 100n", "0 a 100n").replace("out 0 47n", "0 out 47n")
        mirrored = net.replace("a 0 DSI", "0 a DSI").replace("0 out DSCHOTTKY", "out 0 DSCHOTTKY")
        for deck in (net, reversed_caps, net.replace("C1 a 0 100n", ""),
                     net.replace("C2 out 0 47n", ""), mirrored.replace("4k7", "1k5")):
            with self.subTest(net=deck):
                result = compare_filter("reactive ladder", deck)
                self.assertEqual(result.teste, "tran")
                self.assertTrue(result.passou, result.detalhes)
                for run in result.detalhes["runs"].values():
                    self.assertLessEqual(run["release_peak_error_v"], 0.005)
        wrong = analyze_netlist(mirrored.encode())["source"]
        mismatch = compare_filter("wrong polarity", net, wrong)
        self.assertFalse(mismatch.passou)
        self.assertGreater(mismatch.max_diff, 0.05)


class SpiceScaleTests(TestCase):
    def test_probes_require_per_vector_scales_after_single_scale_export(self):
        from circuit2dsp.spice_runtime import load_spice
        from scripts.spice_decks import diode_traces

        spice = load_spice()
        spice.ngSpice_Init(*([None] * 7))
        self.assertEqual(spice.ngSpice_Command(b"set wr_singlescale"), 0)
        try:
            net = ".netlist\nR1 in out 10k\nD1 out 0 DSI\n.end"
            _, _, audio = diode_traces(net, [0., .1, 0.], 48000)
            self.assertEqual(len(audio), 3)
            self.assertGreater(audio[1], 0.)
        finally:
            spice.ngSpice_Command(b"unset wr_singlescale")
