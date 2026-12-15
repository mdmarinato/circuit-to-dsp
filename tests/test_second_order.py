from pathlib import Path
from unittest import TestCase

from circuit2dsp.converter import analyze_netlist


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class SecondOrderTests(TestCase):
    def test_series_resistor_and_inductor_can_exchange_positions(self):
        original = (EXAMPLES / "series_rlc.cir").read_bytes()
        reordered = original.replace(b"R1 in a", b"R1 a out").replace(b"L1 a out", b"L1 in a")
        model = analyze_netlist(original)
        self.assertEqual(model["kind"], "rlc_low_pass")
        self.assertEqual(model["source"], analyze_netlist(reordered)["source"])
        self.assertNotEqual(model["source"], analyze_netlist(original.replace(b"100m", b"200m"))["source"])

    def test_series_rlc_requires_output_at_the_grounded_element(self):
        original = (EXAMPLES / "series_rlc.cir").read_bytes()
        with self.assertRaisesRegex(ValueError, "single series path"):
            analyze_netlist(original.replace(b"C1 out 0", b"C1 a 0"))

    def test_sallen_key_uses_the_feedback_capacitance(self):
        original = (EXAMPLES / "sallen_key.cir").read_bytes()
        model = analyze_netlist(original)
        self.assertEqual(model["kind"], "sallen_key")
        self.assertNotEqual(model["source"], analyze_netlist(original.replace(b"20n", b"40n"))["source"])

    def test_sallen_key_rejects_reversed_feedback(self):
        original = (EXAMPLES / "sallen_key.cir").read_bytes()
        with self.assertRaisesRegex(ValueError, "unity-gain follower"):
            analyze_netlist(original.replace(b"O1 out out b", b"O1 out b out"))
