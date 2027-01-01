from unittest import TestCase
from scripts import check_bmc077_stress as s


class Stress(TestCase):
    def test_jack_is_not_the_pin(self):
        self.assertEqual(s.pin(-5, .7, 0), 0)
        self.assertEqual(s.pin(5, .7, 100000), 2.15)
        self.assertEqual(s.possibilities([2.15, 0, 0, 0, 0, 5], 5), [1, 33])
        self.assertEqual(s.possibilities([5]*6, 5.25), list(range(64)))
        self.assertEqual(len(s.input_sweep()), 36)
        with self.assertRaises(ValueError):
            s.possibilities([1]*5, 5)

    def test_reduce_all_codes_and_detect_wrong_termination(self):
        for code in range(64):
            self.assertEqual(s.ladder(code), (5*code/64, 100000))
        self.assertNotEqual(s.ladder(1, s.NOMINAL[:-1]+(100000,))[0], 5/64)
        for value in (-1, 64, .5, True):
            with self.assertRaises(ValueError):
                s.ladder(value)
        with self.assertRaises(ValueError):
            s.ladder(32, s.NOMINAL[:-1])

    def test_extremes_against_reduction(self):
        for f in (.001, .01, .05):
            report = s.corners(f)
            self.assertEqual(report["corners"], 4096)
            i, r = report["worst_start"], report["worst_ohm"]
            self.assertAlmostEqual(s.ladder(i+1, r)[0]-s.ladder(i, r)[0], report["min_step_v"], places=12)
        self.assertGreater(report["nonmonotonic"], 0)

    def test_spice_confirms_reversal(self):
        sample = s.verify_ladder(s.corners(.05)["worst_ohm"])
        self.assertEqual(sample["passed"], 64)
        self.assertLess(sample["carry_step_v"], -.175)

    def test_asymmetric_drive(self):
        rows = s.impedance_stress()
        self.assertEqual(sum(r["passed"] for r in rows), 256)
        self.assertEqual(rows[0]["max_untrimmed_change_v"], 0)
        self.assertGreater(rows[-1]["max_rth"], rows[-1]["min_rth"])
        self.assertLess(rows[-1]["full_code_v"], 4.921875)

    def test_both_current_directions(self):
        row = s.drive_demand()
        self.assertEqual((row["branches"], row["exceed_min_drive"]), (384, 0))
        self.assertGreater(min(row["max_sink_A"], row["max_source_A"]), 0)
        self.assertLess(row["source_peak_sum_A"], .001)

    def test_full_code_loaded_end_stop(self):
        row = s.loaded(5, 1000, 1/12)
        self.assertFalse(row["feasible"])
        self.assertEqual(row["trim_ohm"], 100000)
        self.assertLess(row["peak_error_v"], 1e-7)
        self.assertGreater(row["max_target_error_v"], .3)
        self.assertGreater(row["max_amp_demand_A"], .004)
        with self.assertRaises(ValueError):
            s.loaded(5, 0, 1/12)

    def test_retrim_does_not_correct_ratio_errors(self):
        from pathlib import Path
        import json
        r = json.loads(Path("database/source-revision-audits/bmc077-stress-1171.json").read_text())
        rows = r["nominal_calibration"]
        self.assertEqual(sum(x["numeric_matches"] for x in rows), 1536)
        self.assertEqual([x["load_ohm"] for x in rows if not x["feasible"]], [1000]*6)
        for corner in r["corners"]:
            self.assertAlmostEqual(corner["min_step_v"], corner["spice"]["carry_step_v"])
            for row in corner["retrim_with_secants"]:
                if row["feasible"]:
                    self.assertLess(abs(row["lsb_v"]-1/12), 1e-7)
                self.assertGreater(row["max_target_error_v"], 1e-7)
