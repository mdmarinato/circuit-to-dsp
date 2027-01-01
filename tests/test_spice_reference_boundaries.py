"""Independent SPICE references may not silently discard circuit records."""
import unittest
from unittest.mock import patch

import numpy as np

from scripts.spice_decks import ac_deck, ac_responses, diode_probes

BASE = ".netlist\nR1 in out 1k\nC1 out 0 10n\nR2 out 0 1k\n.end"


class ReferenceBoundaryTests(unittest.TestCase):
    def test_complete_and_explicit_load_control(self):
        unloaded = BASE.replace("R2 out 0 1k\n", "")
        response = ac_responses({"loaded": BASE, "unloaded": unloaded}, [1000.])
        self.assertAlmostEqual(abs(response["loaded"][0]), .4997534423819311, places=12)
        self.assertAlmostEqual(abs(response["unloaded"][0]), .998031904503645, places=12)
        stimulus = np.r_[0., np.full(31, .25)]
        for netlist, expected in ((BASE, .125), (unloaded, .25)):
            _, _, audio = diode_probes(netlist, stimulus, 48000, ("out",), sweep=False)
            self.assertAlmostEqual(audio["out"][-1], expected, places=10)

    def test_malformed_wrappers_refuse_before_any_worker(self):
        stimulus = np.r_[0., np.full(31, .25)]
        for name, deck in (
            ("missing_end", BASE.removesuffix("\n.end")),
            ("missing_open", BASE.removeprefix(".netlist\n")),
            ("unwrapped", BASE.removeprefix(".netlist\n").removesuffix("\n.end")),
            ("outside_before", "R3 in out 1k\n" + BASE),
            ("outside_after", BASE + "\nR3 out 0 1k"),
            ("nested", BASE.replace("R1 in out 1k", ".netlist\nR1 in out 1k")),
            ("early_end", BASE.replace("R2 out 0 1k", ".end\nR2 out 0 1k")),
            ("empty", ".netlist\n.end"),
        ):
            with self.subTest(name=name), patch("scripts.spice_decks.subprocess.run") as worker:
                for operation in (
                    lambda: ac_deck(deck),
                    lambda: ac_responses({"invalid": deck}, [1000.]),
                    lambda: diode_probes(deck, stimulus, 48000, ("out",), sweep=False),
                ):
                    with self.assertRaisesRegex(ValueError, r"complete.*\.netlist.*\.end"):
                        operation()
                worker.assert_not_called()

    def test_canonical_reference_bytes_and_blank_line_tolerance(self):
        expected = "Linear test circuit\nVIN in 0 AC 1\nR1 in out 1k\nC1 out 0 10n\nR2 out 0 1k\n.end\n"
        self.assertEqual(ac_deck(BASE), expected)
        self.assertEqual(ac_deck("\n\t\n" + BASE.replace("\nR2", "\n\nR2") + "\n\n"), expected)

    def test_explicit_voltage_source_overrides_VR_rheostat_convention(self):
        source = ".netlist\nVREF ref 0 DC 2 AC 1\nR1 ref out 1k\nR2 out 0 1k\n.end"
        self.assertIn("VREF ref 0 DC 2 AC 1", ac_deck(source))
        self.assertNotIn("RVREF ref", ac_deck(source))
        z = ac_responses({"explicit": source}, [1000.], probes=("ref", "out"))["explicit"][0]
        self.assertAlmostEqual(z[0].real, 1., places=12)
        self.assertAlmostEqual(z[1].real, .5, places=12)
        rheostat = ".netlist\nVR1 in out 1k\nR2 out 0 1k\n.end"
        self.assertIn("RVR1 in out 1k", ac_deck(rheostat))
        self.assertAlmostEqual(ac_responses({"rheostat": rheostat}, [1000.])["rheostat"][0].real, .5, places=12)
        for expression in ("AC 1", "DC 2", "0 AC 1", "PULSE(0 1 0 1n 1n 1m 2m)", "sin(0 1 1k)"):
            with self.subTest(expression=expression):
                explicit = ".netlist\nVRAMP ref 0 "+expression+"\nR1 ref out 1k\n.end"
                self.assertIn("VRAMP ref 0 "+expression, ac_deck(explicit))
