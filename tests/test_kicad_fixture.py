"""Check the PDF wires against terminal positions verified by the KiCad XML export."""

from collections import defaultdict
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

import pdfplumber

from circuit2dsp.converter import ROOT, analyze, analyze_netlist


class KiCadFixtureTests(TestCase):
    def assert_vector_matches_native(self, name):
        folder = ROOT / "fixtures/kicad"
        native = json.loads((folder / f"{name}_native.json").read_text())
        result = analyze(folder / f"{name}.pdf")
        values = {}
        nets = defaultdict(list)
        for part in result["graph"]["components"]:
            reference = part["id"].upper()
            if part["literal"] is not None:
                values[reference] = part["literal"]
            for pin in part["pins"]:
                nets[pin["node"]].append(f'{reference}.{pin["role"]}')
                self.assertEqual(len(pin["point"]), 2)
        expected = native[name]
        self.assertEqual(values, {ref: value for ref, value in expected["values"].items()
                                  if value != "IdealOpAmp"})
        expected_nets = dict(expected["nets"])
        for node, label in (("0", "/GND"), ("in", "/IN"), ("out", "/OUT")):
            self.assertCountEqual(nets.pop(node), expected_nets.pop(label))
        self.assertCountEqual([set(pins) for pins in nets.values()], [set(pins) for pins in expected_nets.values()])
        netlist = (ROOT / "examples" / f"{name}.cir").read_bytes()
        self.assertEqual(result["source"], analyze_netlist(netlist)["source"])
        return native

    def test_series_rlc_vector_matches_native_pin_nets(self):
        native = self.assert_vector_matches_native("series_rlc")
        self.assertTrue({"L1.1", "L1.2"} <= set(native["series_rlc_joined"]["nets"]["/OUT"]))
        with self.assertRaisesRegex(ValueError, "L1 has both ends on one node"):
            analyze(ROOT / "fixtures/kicad/series_rlc_joined.pdf")

    def test_sallen_key_vector_matches_native_pin_roles(self):
        native = self.assert_vector_matches_native("sallen_key")
        self.assertTrue({"O1.out", "O1.plus"} <= set(native["sallen_key_swapped"]["nets"]["/OUT"]))
        with self.assertRaisesRegex(ValueError, "OUT feedback to the inverting input"):
            analyze(ROOT / "fixtures/kicad/sallen_key_swapped.pdf")

    def test_exported_wires_meet_the_four_reference_pins(self):
        # Each path runs from a verified terminal to its label or common junction.
        nets = {
            "R1.1 /IN": ((345.6, 244.8), (363.6, 244.8)),
            "R1.2 /OUT": ((385.2, 244.8), (410.4, 244.8)),
            "C1.1 /OUT": ((410.4, 244.8), (410.4, 255.6)),
            "C1.2 /GND": ((410.4, 277.2), (410.4, 295.2)),
        }
        with pdfplumber.open(ROOT / "fixtures/kicad/rc.pdf") as document:
            page = document.pages[0]
            wires = {
                ((round(line["x0"], 2), round(line["top"], 2)),
                 (round(line["x1"], 2), round(line["bottom"], 2)))
                for line in page.lines if line["stroking_color"] == (0.0, 0.588235, 0.0)
            }
            self.assertTrue({"IN", "OUT", "GND"} <= set(page.extract_text().split()))
            for pin, wire in nets.items():
                with self.subTest(pin=pin):
                    self.assertIn(wire, wires)

    def test_pdf_import_matches_native_pin_graph_and_reference_vult(self):
        result = analyze(ROOT / "fixtures/kicad/rc.pdf")
        parts = {part["id"]: part for part in result["graph"]["components"]}
        expected = {
            "r1": (10000, [("1", "in", (363.6, 244.8)), ("2", "out", (385.2, 244.8))]),
            "c1": (100e-9, [("1", "out", (410.4, 255.6)), ("2", "0", (410.4, 277.2))]),
        }
        self.assertEqual(parts.keys(), expected.keys())
        for name, (value, pins) in expected.items():
            with self.subTest(component=name):
                self.assertAlmostEqual(parts[name]["value"], value)
                self.assertEqual([(p["role"], p["node"], p["point"]) for p in parts[name]["pins"]], pins)
        self.assertEqual(result["source"], analyze(ROOT / "examples/vector_rc.pdf")["source"])

    def test_high_pass_pdf_matches_the_kicad_netlist(self):
        result = analyze(ROOT / "fixtures/kicad/high_pass.pdf")
        self.assertEqual(result["kind"], "high_pass")
        self.assertEqual(
            {part["id"]: [(pin["role"], pin["node"], pin["point"]) for pin in part["pins"]]
             for part in result["graph"]["components"]},
            {
                "c1": [("1", "in", (363.6, 244.8)), ("2", "out", (385.2, 244.8))],
                "r1": [("1", "out", (410.4, 255.6)), ("2", "0", (410.4, 277.2))],
            },
        )

    def test_high_pass_pdf_does_not_bridge_the_open_resistor_pin(self):
        with self.assertRaisesRegex(ValueError, "unresolved wire or terminal"):
            analyze(ROOT / "fixtures/kicad/high_pass_open.pdf")

    def test_monochrome_exports_match_color_graphs_and_vult(self):
        for name in ("rc", "high_pass"):
            with self.subTest(circuit=name):
                folder = ROOT / "fixtures/kicad"
                color = analyze(folder / f"{name}.pdf")
                mono = analyze(folder / f"{name}_mono.pdf")
                self.assertEqual(mono["graph"], color["graph"])
                self.assertEqual(mono["source"], color["source"])

    def test_monochrome_export_rejects_open_pin(self):
        with self.assertRaisesRegex(ValueError, "unresolved monochrome KiCad wire or symbol"):
            analyze(ROOT / "fixtures/kicad/high_pass_open_mono.pdf")

    def test_color_exports_without_popups_preserve_pin_graph_and_vult(self):
        for name in ("rc", "high_pass"):
            with self.subTest(circuit=name):
                folder = ROOT / "fixtures/kicad"
                color = analyze(folder / f"{name}.pdf")
                plain = analyze(folder / f"{name}_no_popups.pdf")
                self.assertEqual(plain["source"], color["source"])
                self.assertEqual(
                    [(part["id"], part["literal"], part["pins"]) for part in plain["graph"]["components"]],
                    [(part["id"], part["literal"], part["pins"]) for part in color["graph"]["components"]],
                )

    def test_monochrome_without_popups_preserves_pins_and_vult(self):
        folder = ROOT / "fixtures/kicad"
        for name in ("rc", "high_pass"):
            with self.subTest(circuit=name):
                color = analyze(folder / f"{name}.pdf")
                bare = analyze(folder / f"{name}_mono_no_popups.pdf")
                self.assertEqual(bare["source"], color["source"])
                self.assertEqual(
                    [(part["id"], part["pins"]) for part in bare["graph"]["components"]],
                    [(part["id"], part["pins"]) for part in color["graph"]["components"]],
                )

    def test_monochrome_without_popups_rejects_open_pin(self):
        with self.assertRaisesRegex(ValueError, "unresolved wire or terminal"):
            analyze(ROOT / "fixtures/kicad/high_pass_open_mono_no_popups.pdf")

    def test_short_wire_next_to_ground_label_preserves_high_pass(self):
        folder = ROOT / "fixtures/kicad"
        reference = analyze(folder / "high_pass.pdf")
        short_wire = analyze(folder / "high_pass_short.pdf")
        self.assertEqual(short_wire["source"], reference["source"])
        self.assertEqual(
            [part["pins"] for part in short_wire["graph"]["components"]],
            [part["pins"] for part in reference["graph"]["components"]],
        )

    @skipUnless(shutil.which("kicad-cli"), "requires KiCad CLI")
    def test_replotted_short_wire_and_detached_ground_label(self):
        folder = ROOT / "fixtures/kicad"
        original = (folder / "high_pass_short.kicad_sch").read_bytes()
        # Move only the label 0.25 mm to the right, leaving the short wire intact.
        detached = original.replace(b'(label "GND" (at 144.78', b'(label "GND" (at 145.03')
        self.assertNotEqual(original, detached)
        expected = analyze(folder / "high_pass.pdf")
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "input.kicad_sch"
            pdf = source.with_suffix(".pdf")

            def plot(data, *flags):
                source.write_bytes(data)
                subprocess.run(
                    ["kicad-cli", "sch", "export", "pdf", "--exclude-drawing-sheet",
                     *flags, "-o", pdf.name, source.name],
                    cwd=tmp, capture_output=True, check=True, timeout=30,
                )
                return analyze(pdf)

            for flags in ((), ("--exclude-pdf-property-popups",), ("--black-and-white",)):
                with self.subTest(flags=flags):
                    result = plot(original, *flags)
                    self.assertEqual(result["source"], expected["source"])
                    self.assertEqual([p["pins"] for p in result["graph"]["components"]],
                                     [p["pins"] for p in expected["graph"]["components"]])
                    errors = "ambiguous net label"
                    if "--black-and-white" in flags:
                        errors += "|unresolved monochrome KiCad wire or symbol"
                    with self.assertRaisesRegex(ValueError, errors):
                        plot(detached, *flags)

    def test_rotated_fields_export_matches_native_values_and_pin_topology(self):
        result = analyze(ROOT / "fixtures/kicad/rc_rotated_fields.pdf")
        expected = analyze_netlist(b"R1 in out 22k\nC1 out 0 220n\n")
        self.assertEqual(result["source"], expected["source"])
        self.assertEqual(
            {part["id"]: (part["literal"], [pin["node"] for pin in part["pins"]])
             for part in result["graph"]["components"]},
            {"r1": ("22k", ["in", "out"]), "c1": ("220n", ["out", "0"])},
        )
