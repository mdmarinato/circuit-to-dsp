from unittest import TestCase
from scripts import check_bmc076_dc as d


class Conditional(TestCase):
    def test_shared_reference(self):
        result = d.threshold()
        self.assertEqual(result["compared"], 144)
        self.assertGreater(result["ties"], 0)
        self.assertGreater(result["opposite"], 0)
        self.assertIsNone(d.decision(.012, .012))
        with self.assertRaises(ValueError):
            d.decision(float("nan"), 0)
