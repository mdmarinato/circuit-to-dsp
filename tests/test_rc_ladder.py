from pathlib import Path
from unittest import TestCase

from circuit2dsp.circuit_graph import parse_netlist, to_netlist
from circuit2dsp.converter import analyze, analyze_netlist, pdf_circuit_graph, studio_netlist


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
LADDER = (EXAMPLES / "loaded_rc.cir").read_bytes()


class LadderTests(TestCase):
    def test_pdf_netlist_crosses_pages_and_retains_source_locations(self):
        pdf = EXAMPLES / "loaded_rc_multipage.pdf"
        graph = pdf_circuit_graph(pdf)
        expected_graph = parse_netlist(LADDER.decode())
        self.assertCountEqual(to_netlist(graph).splitlines(), to_netlist(expected_graph).splitlines())
        self.assertEqual(to_netlist(parse_netlist(studio_netlist(pdf))), to_netlist(graph))
        self.assertEqual(
            [(part["id"], part["origin"]["page"], part["origin"]["line"])
             for part in graph["components"]],
            [("r1", 1, 3), ("c1", 1, 4), ("r2", 2, 1), ("c2", 2, 2), ("rload", 2, 3)],
        )
        self.assertEqual(analyze(pdf)["source"], analyze_netlist(LADDER)["source"])

    def test_load_changes_vult_coefficients(self):
        loaded = analyze_netlist(LADDER)
        lighter = analyze_netlist(LADDER.replace(b"22k", b"44k"))
        self.assertEqual(loaded["kind"], "rc_ladder")
        self.assertNotEqual(loaded["source"], lighter["source"])

    def test_load_is_optional(self):
        unloaded = analyze_netlist(LADDER.replace(b"RLOAD out 0 22k\n", b""))
        self.assertEqual(unloaded["kind"], "rc_ladder")

    def test_unrelated_topology_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "one component per position"):
            analyze_netlist(LADDER.replace(b"C2 out 0", b"C2 stage 0"))

    def test_one_rheostat_can_occupy_each_resistive_position(self):
        for name in (b"R1", b"R2", b"RLOAD"):
            with self.subTest(name=name):
                result = analyze_netlist(LADDER.replace(name, b"VR1"), setting=0.25)
                self.assertEqual(result["control"], "VR1")
                self.assertIn("return filter_sample(x, 0.25)", result["source"])

    def test_reject_ambiguous_controls_and_invalid_settings(self):
        netlist = LADDER.replace(b"R1", b"VR1")
        with self.assertRaisesRegex(ValueError, "one variable resistor"):
            analyze_netlist(netlist.replace(b"R2", b"VR2"))
        for setting in (0, 1.01, float("nan")):
            with self.assertRaisesRegex(ValueError, "Resistance fraction"):
                analyze_netlist(netlist, setting=setting)
