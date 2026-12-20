"""Verify graph-driven exports against independent AC measurements."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from circuit2dsp.circuit_graph import parse_netlist, to_netlist
from circuit2dsp.converter import analyze_netlist
from circuit2vult.validate import compare_filter, UnverifiedBlock

ROOT = Path(__file__).resolve().parents[1]


class PassiveNetworks(unittest.TestCase):
    def test_reactive_branch_at_input_in_both_orientations(self):
        for part, value in (("C1", "220n"), ("L1", "50m")):
            for pins in ("in a", "a in"):
                with self.subTest(part=part, pins=pins):
                    deck = f"{part} {pins} {value}\nR1 a out 3k3\nR2 out 0 10k"
                    result = compare_filter("input branch", deck)
                    self.assertEqual(result.detalhes["model"], "passive_network")
                    self.assertTrue(result.passou, result.max_diff)

    def test_normalize_labels_and_preserve_connections(self):
        text = "R1 in a 4k7\nR2 a out 4R7\nC1 out 0 0.1µF\nL1 in out 10mH"
        graph = parse_netlist(text)
        self.assertEqual([part["literal"] for part in graph["components"]], ["4.7k", "4.7", "0.1u", "10m"])
        self.assertEqual(to_netlist(parse_netlist(to_netlist(graph))), to_netlist(graph))
        self.assertEqual(parse_netlist("R1 a b 2MΩ")["components"][0]["value"], 2e6)
        self.assertEqual(parse_netlist("R1 a b 2M")["components"][0]["value"], 2e-3)
        self.assertEqual(parse_netlist("R1 a b 2M2")["components"][0]["value"], 2.2e6)
        for invalid in ("R1 a b 3nF", "C1 a b 3R3", "L1 a b 4k7k", "C1 a b 1.2.3u"):
            with self.assertRaises(ValueError):
                parse_netlist(invalid)

    def test_device_graph_preserves_pins_without_silent_linearization(self):
        text = "R1 in out 1k\nD1 out 0 1N4148\nQ2 c b e BC547\nJ1 d g s J201\nM1 d g s s NMOS"
        graph = parse_netlist(text)
        self.assertEqual(to_netlist(graph), ".netlist\n" + text.lower() + "\n.end")
        self.assertEqual([p["role"] for p in graph["components"][2]["pins"]],
                         ["collector", "base", "emitter"])
        self.assertEqual(graph["components"][4]["pins"][3], {"role": "bulk", "node": "s"})
        with self.assertRaisesRegex(ValueError, "D1"):
            analyze_netlist(text.encode())
        with self.assertRaises(ValueError):
            parse_netlist("M1 d g s NMOS")

    def test_measured_transfer_and_reversed_pins(self):
        for name in ("bridge_rc", "parallel_resonator", "loaded_rl"):
            with self.subTest(name=name):
                net = (ROOT / "examples" / (name + ".cir")).read_text()
                result = compare_filter(name, net)
                self.assertTrue(result.passou)
                self.assertEqual(result.detalhes["model"], "passive_network")
                self.assertEqual(len(result.detalhes["points"]), 64)
                lines = [line.split() for line in net.splitlines()[1:-1]]
                reversed_net = "\n".join(f"{ref} {b} {a} {value}" for ref, a, b, value in reversed(lines))
                self.assertTrue(compare_filter(name, net, analyze_netlist(reversed_net.encode())["source"]).passou)
        self.assertTrue(compare_filter("divider", "R1 in out 2k\nR2 out 0 1k").passou)

    def test_reuse_output_drop_without_overwriting_old_state(self):
        net = (ROOT / "examples/parallel_resonator.cir").read_text()
        for cap in ("out 0", "0 out"):
            for coil in ("out 0", "0 out"):
                with self.subTest(cap=cap, coil=coil):
                    variant = net.replace("C1 out 0", "C1 " + cap).replace("L1 out 0", "L1 " + coil)
                    source = analyze_netlist(variant.encode())["source"]
                    self.assertEqual(source.count("2.0 * y"), 1)
                    self.assertEqual(source.count(" * "), 4)
                    self.assertLess(source.index("val next_1"), source.index("hist_0 = next_0"))
                    self.assertTrue(compare_filter("resonator", net, source).passou)
        bridge = (ROOT / "examples/bridge_rc.cir").read_bytes()
        source = analyze_netlist(bridge)["source"]
        self.assertNotIn("twice_out", next(line for line in source.splitlines() if "val next_0" in line))
        self.assertIn("twice_out", next(line for line in source.splitlines() if "val next_1" in line))
        bad = source.replace("2.0 * y", "1.98 * y")
        self.assertFalse(compare_filter("changed drop", bridge.decode(), bad).passou)

    def test_invalid_graph_and_incomplete_evidence(self):
        for text in ("R1 in out 1k\nC1 out 0 10n\nR2 out dangling 22k",
                     "R1 in a 10k\nR2 a 0 1k\nC1 out 0 1n\nR3 out 0 22k",
                     "L1 in out 1m\nC1 out 0 1u",
                     "R1 in out 1k\nC1 out 0 1n\n.include external"):
            with self.assertRaises(UnverifiedBlock):
                compare_filter("invalid", text)
        with self.assertRaises(UnverifiedBlock):
            compare_filter("partial", "R9 in 0 1k\n.netlist\nR1 in out 1k\nC1 out 0 1n\n.end")
        with self.assertRaises(UnverifiedBlock):
            compare_filter("wrong_rate", "R1 in out 1k\nC1 out 0 1n", sample_rate=44100)

    def test_netlist_cli_records_both_frequency_grids(self):
        run = subprocess.run([sys.executable, ROOT / "circuit2vult/validate.py",
                              "--netlist", ROOT / "examples/bridge_rc.cir"], check=True,
                             capture_output=True, text=True)
        report = json.loads(run.stdout)
        self.assertEqual(report["status"], "passed")
        self.assertGreater(report["points"][-1]["analog_hz"], report["points"][-1]["hz"])
        self.assertEqual(len(report["source_sha256"]), 64)

    def test_staged_cli_compares_supplied_vult_and_detects_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            blocks = path / "blocks.json"
            blocks.write_text(json.dumps({"blocos": [{"nome": "Bridge", "tipo": "VCF"}]}))
            net = (ROOT / "examples/bridge_rc.cir").read_bytes()
            (path / "bridge.cir").write_bytes(net)
            for model, expected in ((net, "passed"), (net.replace(b"47n", b"68n"), "failed")):
                (path / "bridge.vult").write_text(analyze_netlist(model)["source"])
                process = subprocess.run([sys.executable, ROOT / "circuit2vult/validate.py",
                                          blocks, path, "--spice-dir", path], capture_output=True)
                report = json.loads((path / "validation_report.json").read_text())
                self.assertEqual(report["status"], expected)
                self.assertEqual(process.returncode, int(expected == "failed"))
