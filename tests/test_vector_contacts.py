from unittest import TestCase
from circuit2dsp.inspection_vector import attach_packages, zigzag
from circuit2dsp.inspection_wires import trace_wires
from circuit2dsp.circuitjs import passive_lines


class ContactTests(TestCase):
    def test_split_strokes_do_not_imply_a_junction(self):
        lines = [[0, 5, 5, 5], [5, 5, 10, 5], [5, 0, 5, 5], [5, 5, 5, 10]]
        for arms, dot, count in [(4, False, 2), (4, True, 1), (3, False, 1)]:
            pin = {"point": [5, 5]}
            result = trace_wires(
                lines[:arms], [{"pins": [pin]}], lambda *_: dot, tolerance=0.2, gap_limit=1
            )
            self.assertEqual(len({w["net"] for w in result["wires"]}), count)
            self.assertEqual(len(result["contacts"]), 1)
            self.assertEqual(pin["net"] is None, count == 2)

    def test_diagonal_resistor_and_plain_path(self):
        path = [(0, 0)] + [(x + y, x - y) for x, y in enumerate([1, -1, 1, -1, 1], 1)] + [(6, 6)]
        self.assertTrue(zigzag(path))
        self.assertTrue(zigzag(path[::-1]))
        self.assertFalse(zigzag(sorted([(i, i) for i in range(8)])))

    def test_ic_needs_one_outline_and_visible_leads(self):
        for count, boxes, accepted in ((4, 1, True), (3, 1, False), (4, 2, False)):
            label = {"kind": "IC", "id": "U1", "box": [20, 20, 30, 30]}
            lines = [[0, 15, 10, 15], [0, 25, 10, 25], [40, 15, 60, 15], [40, 25, 60, 25]]
            attach_packages([label], [[10, 10, 40, 40]] * boxes, lines[:count])
            self.assertEqual(len(label.get("pins", [])), 4 if accepted else 0)

    def test_explicit_distinct_ground_symbols_share_the_return(self):
        lines = passive_lines("""170 0 0 0 5 3
O 20 0 60 0 0
g 20 20 20 30 0
g 40 20 40 30 0
r 0 0 20 0 0 100
r 20 0 20 20 0 200
c 20 0 40 20 0 47e-9""")
        self.assertEqual(lines.splitlines()[-2:], ["r2 out 0 200", "c1 out 0 0.000000047"])
