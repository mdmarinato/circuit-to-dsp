from copy import deepcopy
import unittest

from scripts.check_circuitjs_ecl_tank import F_IDEAL, summarize, validate


def trace(tank=.4, *, wrong_load=False):
    rows = []
    for index, value in enumerate((-.4, tank), 1):
        currents = [0.] * 38
        currents[26] = value / 4474
        currents[30] = value / (100 if wrong_load else 4474)
        rows.append(f"{index / 4} 0 {value} -.6 -5.2 | " + " ".join(map(str, currents)))
    return "\n".join(rows)


class ECLTankTest(unittest.TestCase):
    def test_interpolates_probe_crossing_from_bound_numeric_rows(self):
        r = summarize(trace(), 2, .25, 4474)
        self.assertAlmostEqual(r["zero_crossings"]["first_rising_s"], .375)
        self.assertAlmostEqual(r["strong_crossings"]["first_rising_s"], .46875)

    def test_rejects_wrong_branch_mapping_and_truncation(self):
        for raw in (trace(wrong_load=True), trace().splitlines()[0], trace(tank=float("nan"))):
            with self.assertRaises(ValueError):
                summarize(raw, 2, .25, 4474)

    def test_frequency_without_output_swing_does_not_qualify(self):
        nominal = {"strong_crossings": {"late_frequency_hz": F_IDEAL, "late_crossings": 14, "first_rising_s": .011},
                   "late_peak_to_peak_v": 1.2}
        controls = {case: deepcopy(nominal) for case in ("original", "half_step", "reset")}
        controls["reset"]["strong_crossings"]["first_rising_s"] = .066
        controls["damped"] = {"strong_crossings": {"first_rising_s": None},
                              "zero_crossings": {"late_crossings": 14, "late_frequency_hz": F_IDEAL},
                              "late_peak_to_peak_v": .0018}
        validate(controls)
        controls["original"]["late_peak_to_peak_v"] = .0018
        with self.assertRaisesRegex(ValueError, "sustained"):
            validate(controls)
