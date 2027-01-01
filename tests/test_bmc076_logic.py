from unittest import TestCase
from scripts import check_bmc076_logic as logic
from scripts.check_bmc072_truth_tables import gate


class Logic(TestCase):
    def test_all_96(self):
        self.assertEqual(len(logic.TABLE)*len(logic.BINARY), 96)
        for kind in logic.TABLE:
            for c, a, b, d in logic.BINARY:
                self.assertEqual(logic.settled(kind, (c, a, b, d)), tuple(gate(kind, c, i) for i in (a, b, d)))
        with self.assertRaises(ValueError):
            logic.settled("AND", (None, 1, 0, 1))

    def test_one_unknown_cannot_split_into_three_independent_decisions(self):
        self.assertEqual(logic.possible("AND", (None, 1, 1, 1)), {(0, 0, 0), (1, 1, 1)})
        self.assertEqual(logic.possible("XOR", (None, 0, 1, 0)), {(0, 1, 0), (1, 0, 1)})
        for masks in logic.audit().values():
            self.assertEqual(len(masks), 81)
            self.assertTrue(all(0 < v <= 255 for v in masks))
            self.assertEqual(masks[-1], 255)
        with self.assertRaises(ValueError):
            logic.possible("AND", (2, 0, 0, 1))
