import json
from unittest import TestCase

from scripts.check_easyeda_stack_headers import check, compare_pair, header, pcb


def board(sex, nets, *, ref="J1", name="CTRLTOP", shift="0.000"):
    from decimal import Decimal

    rows = [f"LIB~0~0~package`HDR-{sex}-2.54_1X10`BOM_Supplier Part`TEST`",
            f"TEXT~P~0~0~0~0~0~3~~0~{ref}",
            f"TEXT~N~0~0~0~0~0~3~~0~{name}"]
    rows.extend(f"PAD~ELLIPSE~{10*i}~{Decimal(shift)}~5~5~11~{net}~{i}~1.75"
                for i, net in enumerate(nets, 1))
    return ["#@$".join(rows)]


class EasyedaStackHeadersTest(TestCase):
    def setUp(self):
        self.control = ["T12+", "SIGNAL", *["AGND"] * 7, "T12-"]
        self.main = ["+12V", "OUT", *["GND"] * 7, "-12V"]
        self.aliases = {"T12+": "+12V", "T12-": "-12V", "SIGNAL": "OUT", "AGND": "GND"}

    def pair(self, *, offset="0.000"):
        c = header(board("M", self.control), "J1", "CTRLTOP", "M")
        m = header(board("F", self.main, shift=offset), "J1", "CTRLTOP", "F")
        return c, m

    def test_same_number_in_declared_frame_and_reverse_supply_control(self):
        c, m = self.pair(offset="0.001")
        straight = compare_pair(c, m, self.aliases)
        self.assertEqual((straight["net_mismatches"], straight["coordinate_mismatches"]), (0, 0))
        reverse = compare_pair(c, m, self.aliases, reverse=True)
        self.assertEqual(reverse["coordinate_mismatches"], 10)
        self.assertFalse(reverse["pad_pairs"][0]["alias_matches"])
        self.assertFalse(reverse["pad_pairs"][-1]["alias_matches"])

    def test_net_and_coordinate_mismatches_are_independent(self):
        self.main[1] = "WRONG"
        c, m = self.pair(offset="0.01")
        result = compare_pair(c, m, self.aliases)
        self.assertEqual((result["net_mismatches"], result["coordinate_mismatches"]), (1, 10))
        with self.assertRaisesRegex(ValueError, "alias is missing"):
            compare_pair(c, m, {})

    def test_refuses_conflicting_footprint_duplicate_pad_and_wrong_sex(self):
        shape, = board("M", self.control)
        with self.assertRaisesRegex(ValueError, "one explicit"):
            header([shape, shape], "J1", "CTRLTOP", "M")
        with self.assertRaisesRegex(ValueError, "Duplicate pad"):
            header([shape.replace("~T12-~10~", "~T12-~1~")], "J1", "CTRLTOP", "M")
        with self.assertRaisesRegex(ValueError, "package"):
            header([shape], "J1", "CTRLTOP", "F")

    def test_refuses_values_that_could_hide_pads_or_move_the_alignment(self):
        shape, = board("M", self.control)
        with self.assertRaisesRegex(ValueError, "unlabelled"):
            header([shape.replace("~SIGNAL~2~", "~~2~")], "J1", "CTRLTOP", "M")
        with self.assertRaisesRegex(ValueError, "row geometry"):
            header([shape.replace("~20~0.000~", "~20.1~0.000~")], "J1", "CTRLTOP", "M")
        with self.assertRaisesRegex(ValueError, "Duplicate EasyEDA JSON"):
            pcb(b'{"head":{"docType":"3","docType":"1"},"shape":[]}')
        raw = json.dumps({"head": {"docType": "3"}, "shape": [shape]}).encode()
        with self.assertRaisesRegex(ValueError, "exact pinned"):
            check("tom-yum", raw, raw)
