"""Synthetic PDF fixtures for the RC reader's supported wiring conventions."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from circuit2dsp.converter import analyze


def vector_fixture(rotation=0, scale=1, crossing=False, split=False, dot=False, tee=False,
                   ground_symbol=False, ground_gap=0, ground_label=False, ground_on_output=False,
                   routed_wire=None, sideways_capacitor=False, ground_offsets=(0, 4, 8), triangle_ground=False):
    wires = [
        "45 139 m 85 139 l", "125 139 m 190 139 l", "190 139 m 237 139 l",
        "190 139 m 190 98 l", "180 98 m 200 98 l", "180 91 m 200 91 l",
        "190 91 m 190 52 l",
    ]
    if crossing:
        wires.append("237 139 m 270 139 l" if not split else "237 139 m 255 139 l")
        wires.append("190 52 m 255 52 l")
        wires.append("255 52 m 255 151 l" if not split else "255 52 m 255 139 l")
        if split:
            wires.extend(("255 139 m 270 139 l", "255 139 m 255 151 l"))
    if tee:
        wires.append("237 139 m 262 139 l")
        wires.append("247 139 m 247 113 l")
    labels = [(35, 144, "IN"), (229, 144, "OUT"), (180, 38, "GND"),
              (90, 160, "R1"), (106, 160, "10k"), (202, 95, "C1"), (220, 95, "100n")]
    if sideways_capacitor:
        wires[3:] = [
            "190 139 m 190 100 l", "190 100 m 199 100 l",
            "199 90 m 199 110 l", "206 90 m 206 110 l",
            "206 100 m 239 100 l", "239 100 m 239 52 l",
        ]
        labels = [label for label in labels if label[2] not in ("C1", "100n", "GND")]
        labels.extend([(192, 119, "C1"), (209, 119, "100n"), (229, 38, "GND")])
    if ground_symbol:
        if not ground_label:
            labels = [label for label in labels if label[2] != "GND"]
        x, y = (237, 113) if ground_on_output else (190, 52)
        if ground_on_output:
            wires.append("237 139 m 237 113 l")
        else:
            wires[6] = f"190 91 m 190 {y + ground_gap} l"
        if not triangle_ground:
            wires.extend(f"{x - half} {y - offset} m {x + half} {y - offset} l"
                     for half, offset in zip((9, 6, 3), ground_offsets))
    if routed_wire:
        # The output branch takes a two-corner detour before reaching the capacitor.
        route = ["190 139 m 190 126 l", "190 126 m 172 126 l",
                 "172 126 m 172 112 l", "172 112 m 190 112 l", "190 112 m 190 98 l"]
        if routed_wire == "bent":
            route = ["190 139 m 190 126 l 172 126 l 172 112 l 190 112 l 190 98 l"]
        elif routed_wire == "gap":
            route = ["190 139 m 190 126 l 172 126 l",
                     "172 125.75 m 172 112 l 190 112 l 190 98 l"]
        elif routed_wire == "subpaths":
            route = ["190 139 m 190 126 l 172 126 l 172 112 m 190 112 l 190 98 l"]
        elif routed_wire == "diagonal":
            route = ["190 139 m 172 126 l 172 112 l 190 112 l 190 98 l"]
        wires[3:4] = route
    commands = [f"{scale} 0 0 {scale} 0 0 cm", "85 133 40 12 re S"]
    commands.extend(f"{wire} S" for wire in wires)
    if triangle_ground:
        commands.append("181 52 m 199 52 l 190 42 l h S")

    if dot:
        commands.append(
            "257 139 m 257 140.105 256.105 141 255 141 c "
            "253.895 141 253 140.105 253 139 c 253 137.895 253.895 137 255 137 c "
            "256.105 137 257 137.895 257 139 c h f"
        )
    commands.extend(f"BT /F1 8 Tf 1 0 0 1 {x} {y} Tm ({label}) Tj ET"
                    for x, y, label in labels)
    stream = "\n".join(commands) + "\n"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {300 * scale} {210 * scale}] "
        f"/Rotate {rotation} /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(stream)} >>\nstream\n{stream}endstream",
    ]
    pdf = "%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += f"{number} 0 obj\n{body}\nendobj\n"
    xref = len(pdf)
    pdf += "xref\n0 6\n0000000000 65535 f \n"
    pdf += "".join(f"{offset:010} 00000 n \n" for offset in offsets)
    pdf += f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    return pdf.encode("ascii")


class VectorTopologyTests(TestCase):
    def analyze_fixture(self, **options):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.pdf"
            path.write_bytes(vector_fixture(**options))
            return analyze(path)

    def assert_same_circuit(self, result):
        baseline = self.analyze_fixture()
        self.assertEqual(result["source"], baseline["source"])
        self.assertEqual(
            {part["id"]: (part["value"], {pin["node"] for pin in part["pins"]})
             for part in result["graph"]["components"]},
            {"r1": (10000, {"in", "out"}), "c1": (100 * 1e-9, {"out", "0"})},
        )

    def test_quarter_turn_rotations_keep_topology_and_coefficients(self):
        for rotation in (90, 180, 270):
            with self.subTest(rotation=rotation):
                self.assert_same_circuit(self.analyze_fixture(rotation=rotation))

    def test_uniform_rescaling_keeps_topology_and_coefficients(self):
        for scale in (0.45, 2.5):
            with self.subTest(scale=scale):
                self.assert_same_circuit(self.analyze_fixture(scale=scale))

    def test_tee_connects_to_the_middle_of_a_wire(self):
        self.assert_same_circuit(self.analyze_fixture(tee=True))

    def test_crossing_without_dot_keeps_nets_separate(self):
        for split in (False, True):
            with self.subTest(split=split):
                self.assert_same_circuit(self.analyze_fixture(crossing=True, split=split))

    def test_dot_joins_crossing_nets_and_conflict_blocks_export(self):
        for split in (False, True):
            with self.subTest(split=split):
                with self.assertRaisesRegex(ValueError, "conflicting net labels"):
                    self.analyze_fixture(crossing=True, split=split, dot=True)


    def test_ground_symbol_keeps_graph_and_coefficients_without_text(self):
        for rotation, scale in ((0, 1), (90, 0.45), (180, 1), (270, 2.5)):
            with self.subTest(rotation=rotation, scale=scale):
                self.assert_same_circuit(self.analyze_fixture(ground_symbol=True,
                                                             rotation=rotation, scale=scale))

    def test_symbol_and_ground_label_can_agree(self):
        self.assert_same_circuit(self.analyze_fixture(ground_symbol=True, ground_label=True))

    def test_nearby_disconnected_symbol_cannot_ground_the_capacitor(self):
        with self.assertRaisesRegex(ValueError, "ground symbol has no connected lead"):
            self.analyze_fixture(ground_symbol=True, ground_gap=0.25)

    def test_ground_symbol_on_output_is_a_conflict(self):
        with self.assertRaisesRegex(ValueError, "conflicting net labels"):
            self.analyze_fixture(ground_symbol=True, ground_on_output=True)


    def test_bent_wire_matches_equivalent_separate_line_segments(self):
        for rotation, scale in ((0, 1), (90, 0.45), (270, 2.5)):
            with self.subTest(rotation=rotation, scale=scale):
                separate = self.analyze_fixture(rotation=rotation, scale=scale, routed_wire="segments")
                bent = self.analyze_fixture(rotation=rotation, scale=scale, routed_wire="bent")
                self.assert_same_circuit(bent)
                self.assertEqual(bent["graph"], separate["graph"])

    def test_near_miss_between_wire_paths_stays_open(self):
        with self.assertRaisesRegex(ValueError, "unresolved wire or terminal"):
            self.analyze_fixture(routed_wire="gap")

    def test_move_inside_one_painted_path_does_not_create_a_wire(self):
        with self.assertRaisesRegex(ValueError, "unresolved wire or terminal"):
            self.analyze_fixture(routed_wire="subpaths")

    def test_diagonal_inside_wire_path_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "diagonal or zero-length wire"):
            self.analyze_fixture(routed_wire="diagonal")


    def test_sideways_capacitor_preserves_pin_graph_and_coefficients(self):
        for rotation in (0, 90):
            with self.subTest(rotation=rotation):
                self.assert_same_circuit(
                    self.analyze_fixture(sideways_capacitor=True, rotation=rotation)
                )

    def test_uneven_ground_bar_spacing_preserves_circuit(self):
        for rotation in (0, 90, 270):
            with self.subTest(rotation=rotation):
                self.assert_same_circuit(self.analyze_fixture(
                    ground_symbol=True, ground_offsets=(0, 3, 8), rotation=rotation
                ))

    def test_uneven_ground_bars_do_not_bridge_open_lead(self):
        with self.assertRaisesRegex(ValueError, "ground symbol has no connected lead"):
            self.analyze_fixture(ground_symbol=True, ground_offsets=(0, 3, 8), ground_gap=0.25)

    def test_triangular_ground_preserves_circuit_under_rotation(self):
        for rotation in (0, 90, 180, 270):
            with self.subTest(rotation=rotation):
                self.assert_same_circuit(self.analyze_fixture(
                    ground_symbol=True, triangle_ground=True, rotation=rotation
                ))

    def test_triangular_ground_rejects_open_lead(self):
        with self.assertRaisesRegex(ValueError, "ground symbol has no connected lead"):
            self.analyze_fixture(ground_symbol=True, triangle_ground=True, ground_gap=0.25)
