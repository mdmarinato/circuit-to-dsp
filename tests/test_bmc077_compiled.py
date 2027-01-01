from unittest import TestCase
from scripts import check_bmc077_compiled as v


class Settled(TestCase):
    def test_exact_words(self):
        rows = v.compare(range(64))
        self.assertEqual([x["refused"] for x in rows["js"]], [[], [], []])

    def test_no_analog_or_missing_bits(self):
        for row in ([0]*5, [1]*7, [.5]*6, [2]*6, [None]*6):
            with self.assertRaises(ValueError):
                v.render(v.SOURCE, [row], 6)
