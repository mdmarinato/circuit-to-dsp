"""Keep a known solver failure distinct from truncated or unverifiable evidence."""

from copy import deepcopy
import unittest

from scripts.check_circuitjs_vco_wrap import MARKER, STEP, compare_solver_boundaries, summarize


def row(i, control, output):
    return (f"{i * STEP} 0 {control/2} {control/2} 1 2 {output} {control} 0 5 | "
            + "0 " * 32 + "\n")


class VcoWrapTest(unittest.TestCase):
    def test_wrap_and_output_crossing_are_separate_observations(self):
        result = summarize(row(1, 4.9, 0) + row(2, 1., 5), 2, STEP)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["rising_rail_crossings"], 1)
        self.assertEqual(result["control_wraps_s"], [2 * STEP])

    def test_exit_zero_is_not_complete_if_the_explicit_simulator_stop_follows(self):
        result = summarize(row(1, 4.9, 0) + MARKER, 3, STEP)
        self.assertEqual(result["status"], "convergence_failed")
        self.assertEqual(result["completed_steps"], 1)
        self.assertEqual(summarize(MARKER, 3, STEP)["completed_steps"], 0)
        for raw, count in ((row(1, 4.9, 0), 2), (row(1, 4.9, 0) + MARKER, 1)):
            with self.assertRaises(ValueError):
                summarize(raw, count, STEP)

    def test_wrong_control_column_and_nonfinite_currents_fail(self):
        good = row(1, 4., 0)
        for bad in (good.replace("2.0 2.0", "2.0 3.0"), good.replace("| 0 ", "| nan ", 1)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                summarize(bad, 1, STEP)


    def test_solver_compare_checks_case_identity_and_boundaries_not_hash(self):
        fixture = {"source_sha256": "deck", "step_s": STEP, "status": "convergence_failed",
                   "completed_steps": 6400, "rising_rail_crossings": 43,
                   "rising_crossings_after_first_wrap": 0, "trace_sha256": "dense"}
        matrix = {mode: {"ramp": dict(fixture)} for mode in ("auto", "dense", "sparse")}
        matrix["sparse"]["ramp"]["trace_sha256"] = "sparse"
        self.assertTrue(compare_solver_boundaries(matrix)["mode_and_case_results_match"])
        for field, bad in (("completed_steps", 6401), ("source_sha256", "wrong deck"),
                           ("rising_crossings_after_first_wrap", 1)):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                mutant = deepcopy(matrix)
                mutant["sparse"]["ramp"][field] = bad
                compare_solver_boundaries(mutant)
        with self.assertRaisesRegex(ValueError, "three explicit"):
            compare_solver_boundaries({"auto": matrix["auto"]})
