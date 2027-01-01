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

    def test_reduce_all_codes_and_detect_wrong_termination(self):
        for code in range(64):
            self.assertEqual(s.ladder(code), (5*code/64, 100000))
        self.assertNotEqual(s.ladder(1, s.NOMINAL[:-1]+(100000,))[0], 5/64)
        for value in (-1, 64, .5, True):
            with self.assertRaises(ValueError):
                s.ladder(value)
        with self.assertRaises(ValueError):
            s.ladder(32, s.NOMINAL[:-1])
