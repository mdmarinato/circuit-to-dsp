"""A good input-current ratio cannot certify virtual-ground operation."""
from copy import deepcopy
import unittest

from scripts.check_that4301_rms_input_bias import summarize


def windows():
    def case(v, i):
        point = {"detector_v": v, "current_rms_a": i, "current_dc_a": 0.,
                 "pin_min_v": -.004, "pin_max_v": .004}
        return [dict(point), dict(point)]
    return {"high": case(.112, 70e-6), "low": case(-.008, 7e-6)}


class That4301InputBiasTest(unittest.TestCase):
    def test_nominal_voltage_scale_and_ground(self):
        r = summarize(windows())
        self.assertTrue(r["all_checks_passed"])
        self.assertAlmostEqual(r["detector_scale_mv_per_db"], 6)

    def test_railed_pin_is_blocked_even_with_exact_current_and_detector_scale(self):
        data = windows()
        data["high"][-1]["pin_min_v"] = -15.5
        data["high"][-1]["pin_max_v"] = -15.45
        r = summarize(data)
        self.assertTrue(r["checks_passed"]["input_current_ratio"])
        self.assertTrue(r["checks_passed"]["detector_scale"])
        self.assertFalse(r["checks_passed"]["input_near_virtual_ground"])
        self.assertFalse(r["all_checks_passed"])

    def test_unsettled_and_false_scale_are_localized(self):
        data = windows()
        data["high"][0]["detector_v"] += .02
        self.assertFalse(summarize(data)["checks_passed"]["detector_settled"])
        data = windows()
        data["low"] = [dict(q, detector_v=.110) for q in data["low"]]
        self.assertFalse(summarize(data)["checks_passed"]["detector_scale"])

    def test_bad_ratios_and_nonfinite_probes_do_not_score(self):
        table = windows()
        for current in (0., 7e-5, float("nan")):
            data = deepcopy(table)
            data["low"][-1]["current_rms_a"] = current
            with self.subTest(current=current), self.assertRaises(ValueError):
                summarize(data)
