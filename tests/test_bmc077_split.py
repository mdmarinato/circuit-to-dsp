from unittest import TestCase
from scripts.check_bmc077_split import measure


class Split(TestCase):
    def test_both_parts_required(self):
        report = measure()
        self.assertEqual(len(report["rows"]), 4)
        for row in report["rows"]:
            self.assertEqual(row["passed"], 133)
            self.assertGreater(row["high_only_misses"], 100)
        self.assertFalse(report["single_float_refusals_resolved"])
