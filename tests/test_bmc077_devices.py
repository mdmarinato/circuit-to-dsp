from pathlib import Path
from unittest import TestCase
from scripts import check_bmc077_devices as d


class Devices(TestCase):
    def test_pin_direction_and_missing_contacts(self):
        pins = d.buffer_pins()["pins_1_to_16"]
        self.assertEqual([pins[i-1] for i in (1, 8, 14, 15)], ["v5", "gnd", "bit6_in", "bit6_out"])
        self.assertEqual([i for i, p in enumerate(pins, 1) if "NC" in p], [13, 16])
        for altered in ({2: "bit1_in", 3: "bit1_out"}, {13: "gnd"}, {1: "vp"}):
            with self.assertRaises(ValueError):
                d.buffer_pins({**d.BUF, **altered})
        with self.assertRaises(ValueError):
            d.review_buffer(Path("missing"))

    def test_uncertain_threshold_and_off_table(self):
        self.assertEqual([d.classify(x, 5) for x in (-1, 0, 1.5, 1.51, 3.49, 3.5, 5, 6)],
                         [None, 0, 0, None, None, 1, 1, None])
        for rail in (4.75, 5.25):
            self.assertIsNone(d.classify(4.5, rail))

    def test_feedback_conflict_and_second_section(self):
        amp = d.amp_pins()
        self.assertEqual(amp["functions"][6], "2OUT")
        self.assertFalse(amp["pm12_swing_verified"])
        with self.assertRaises(ValueError):
            d.amp_pins({**d.AMP, 7: "minus_feedback"})

    def test_supply_mismatch(self):
        from scripts.check_bmc077_visible_roles import measure
        visible = measure()
        receipt = d.json.loads(Path("database/source-revision-audits/bmc077-devices-1162.json").read_text())
        self.assertEqual(receipt["regulator"], d.regulator(visible))
        self.assertEqual(receipt["buffer"], d.buffer_pins())
        self.assertEqual(receipt["amplifier"], d.amp_pins())
        self.assertFalse(receipt["regulator"]["meets_recommendation"])
        with self.assertRaises(ValueError):
            d.regulator(dict(visible, capacitors=visible["capacitors"][:-1]))
