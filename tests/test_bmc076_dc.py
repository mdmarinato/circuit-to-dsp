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

    def test_threshold_source_selected_once(self):
        self.assertEqual(d.joint("XOR", (.05,)*4), {(0, 0, 0)})
        self.assertEqual(d.joint("AND", (.05,)*4), {(0, 0, 0), (1, 1, 1)})
        self.assertEqual(d.conflicts()["cases"], 3750)

    def test_no_12v_interpolation(self):
        self.assertEqual(d.conditioning()["compared"], 40)
        self.assertIsNone(d.receiver(11.5, 12))
        self.assertIsNone(d.receiver(4, 10))
        self.assertEqual(d.receiver(7, 10), 1)

    def test_one_common_pulldown_three_loads(self):
        row = d.fanout()
        self.assertEqual(row["compared"], 18)
        self.assertAlmostEqual(row["peak_missing_fanout_v"], .2)

    def test_output_demand_is_not_guaranteed_swing(self):
        row = d.output()
        self.assertEqual((row["rows"], row["compared"]), (40, 80))
        self.assertEqual(row["above_CD4001B_25C_minimum"], 24)
        self.assertEqual(row["forced_12V_above_5V"], 4)

    def test_dual_supply_and_reference(self):
        self.assertEqual(d.rails()["compared"], 27)

    def test_coupled_demand_changes_threshold(self):
        row = d.joined()
        self.assertEqual((row["compared"], row["words"]), (480, 96))
        self.assertGreater(row["max_filtered_rail_drop_v"], .3)

    def test_missing_shunt_ground_refused_before_spice(self):
        with self.assertRaisesRegex(ValueError, "two nodes"):
            d.compare([(["R@shunt @out 2200"], {"out": 0.})])
