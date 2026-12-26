"""Keep matching current separate from correct ramp clamping."""

from unittest import TestCase

from scripts.check_ca72_hold import classify, summarize
from scripts.check_ca72_tracking import GRID


class HoldTests(TestCase):
    def test_conducting_reset_cannot_certify_hold(self):
        held = dict(ramp_v=-2.00000001, hold_a=-1e-5, q10_a=0., i_exp_a=1e-5)
        conducting = dict(ramp_v=-1.7, hold_a=.3, q10_a=-.30001, i_exp_a=1e-5)
        self.assertEqual(classify(held, .001), "held")
        self.assertEqual(classify(conducting, 1.), "reset_conducting")
        rows = [dict(key=k, range=r, relative_error=0., state="held") for r, k in GRID]
        rows[0]["state"] = classify(conducting, 1.)
        self.assertEqual(summarize(rows)["current_matches"], 90)
        self.assertEqual(summarize(rows)["held_matches"], 89)
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            summarize(rows[:-1] + rows[1:2])

    def test_wrong_switch_and_reversed_probe_are_rejected(self):
        obs = dict(ramp_v=-1.7, hold_a=.3, q10_a=-.30001, i_exp_a=1e-5)
        with self.assertRaisesRegex(ValueError, "switch current"):
            classify(obs, .001)
        with self.assertRaisesRegex(ValueError, "balance"):
            classify(dict(obs, q10_a=.30001), 1.)

    def test_hint_is_for_dc_only(self):
        from scripts.check_ca72_r8_reference import native

        with self.assertRaisesRegex(ValueError, "DC diagnostics only"):
            native("", 0., b"", reset_hint=True)
