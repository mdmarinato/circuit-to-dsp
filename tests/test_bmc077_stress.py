from unittest import TestCase
from scripts import check_bmc077_stress as s


class Stress(TestCase):
    def test_jack_is_not_the_pin(self):
        self.assertEqual(s.pin(-5, .7, 0), 0)
        self.assertEqual(s.pin(5, .7, 100000), 2.15)
        self.assertEqual(s.possibilities([2.15, 0, 0, 0, 0, 5], 5), [1, 33])
        self.assertEqual(s.possibilities([5]*6, 5.25), list(range(64)))
        self.assertEqual(len(s.input_sweep()), 36)
        with self.assertRaises(ValueError):
            s.possibilities([1]*5, 5)
