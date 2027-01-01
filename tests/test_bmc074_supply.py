from unittest import TestCase
from scripts import check_bmc074_supply as s


class Supply(TestCase):
    def test_alternate_channel_order(self):
        pins = s.json.loads(s.AUDIT.read_text())["visible_amplifier_pins"]
        row = s.contacts(pins)
        self.assertEqual(row["tips"]["-2"], "negative_2")
        self.assertFalse(row["assembled_wiring_verified"])
        with self.assertRaises(ValueError):
            s.contacts({**pins, "8": pins["14"]})
        with self.assertRaises(ValueError):
            s.review(s.AUDIT)

    def test_rail_coupling(self):
        r = s.sweep()
        self.assertEqual(r["compared"], 200)
        self.assertGreater(r["max_shift_from_other_control_v"], 1e-5)
        self.assertAlmostEqual(s.offsets(15, 0, 1)[2], -s.offsets(15, 0, 1)[3])
        with self.assertRaises(ValueError):
            s.offsets(15, 1.1, 0)

    def test_impossible_output_demand(self):
        for row in s.headroom():
            self.assertEqual(row["signed_demands"], 162)
            self.assertGreater(row["outside_filtered_rails"], 0)
            self.assertFalse(row["inside_rails_verified_as_linear"])
