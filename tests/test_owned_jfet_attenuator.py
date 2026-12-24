"""Authored DC qualification; no physical device or production importer."""
import unittest

from scripts.check_owned_jfet_attenuator import check, channel, solve


class OwnedJFETAttenuatorTests(unittest.TestCase):
    def test_loaded_solution_matches_independent_native_jfet(self):
        result = check()
        self.assertEqual(result["points"], 51)
        self.assertEqual(result["hardware"], "not_run")
        endpoints = result["endpoints"]
        for index in (0, 1):
            self.assertGreater(endpoints["-1.6"][index]["ratio"], endpoints["-0.8"][index]["ratio"])
            self.assertGreater(endpoints["-0.8"][index]["ratio"], endpoints["-0.4"][index]["ratio"])

    def test_guard_rejects_unqualified_bias_and_voltage(self):
        for inputs in ((0.081, -0.8), (0.0, 0.1), (0.0, -2.5)):
            with self.subTest(inputs=inputs), self.assertRaisesRegex(ValueError, "outside"):
                solve(*inputs)
        with self.assertRaisesRegex(ValueError, "reverse-gate"):
            channel(-0.06, 0.04, 0.0)
