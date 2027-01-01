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
