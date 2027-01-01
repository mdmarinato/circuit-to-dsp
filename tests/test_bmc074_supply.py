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
