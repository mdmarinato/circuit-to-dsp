import unittest

from scripts.check_easyeda_schematic_headers import check, labels_for, pin_points, point, shapes, wire_paths


def flag(x, y, label, kind="part_netLabel_netPort"):
    return f"F~{kind}~{x}~{y}~0^^{x}~{y}^^{label}~blue"


class EasyEDASchematicHeadersTest(unittest.TestCase):
    def test_explicit_junction_required_for_segment_interior(self):
        lines = ["W~0 0 20 0", "W~10 10 10 0", flag(20, 0, "GND")]
        anchor = point(["10", "10"])
        self.assertIsNone(labels_for(*wire_paths(lines), anchor))
        self.assertEqual(labels_for(*wire_paths(lines + ["J~10~0"]), anchor), "GND")
        self.assertIsNone(labels_for(*wire_paths(lines + ["J~11~0"]), anchor))

    def test_unmarked_crossing_does_not_connect(self):
        lines = ["W~0 0 20 0", "W~10 -10 10 10", flag(20, 0, "A"), flag(10, -10, "B")]
        anchor = point(["10", "10"])
        self.assertEqual(labels_for(*wire_paths(lines), anchor), "B")
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            labels_for(*wire_paths(lines + ["J~10~0"]), anchor)

    def test_no_global_label_aliasing_or_unsupported_flag(self):
        lines = ["W~0 0 10 0", "W~20 0 30 0", flag(30, 0, "A")]
        self.assertIsNone(labels_for(*wire_paths(lines), point(["0", "0"])))
        lines.append(flag(10, 0, "A", "unknown"))
        with self.assertRaisesRegex(ValueError, "Unsupported flag"):
            labels_for(*wire_paths(lines), point(["0", "0"]))

    def test_connector_number_and_electrical_anchor_not_display_label(self):
        header = "LIB~0~0#@$T~P~~~~~~~~~~~J1#@$T~N~~~~~~~~~~~UPPER"
        pins = [f"P~show~0~{n}~0~{n*10}~180^^0~{n*10}" for n in range(1, 11)]
        symbol = "#@$".join([header, *pins])
        self.assertEqual(pin_points([symbol], "J1", "UPPER")[10], point(["0", "100"]))
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            pin_points([symbol.replace("^^0~10#", "^^1~10#", 1)], "J1", "UPPER")
        with self.assertRaisesRegex(ValueError, "exactly one"):
            pin_points([symbol, symbol], "J1", "UPPER")

    def test_moved_flag_and_source_identity_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "flag anchor"):
            wire_paths([flag(1, 2, "A").replace("^^1~2", "^^1~3")])
        with self.assertRaisesRegex(ValueError, "pinned schematic"):
            check("kra-pao", b"{}", b"{}", b"", b"")
        with self.assertRaisesRegex(ValueError, "one explicitly"):
            shapes(b'{"schematics":[]}')
