import unittest

from scripts.check_owned_jfet_feedthrough import check


class OwnedJfetFeedthroughTests(unittest.TestCase):
    def test_bridged_capacitor_retains_gate_feedthrough_for_both_biases(self):
        result = check()
        self.assertEqual(result["points_per_case"], 16)
        self.assertEqual([row["input_v"] for row in result["cases"]], [-0.06, 0.06])
        self.assertEqual(result["hardware"], "not_run")
