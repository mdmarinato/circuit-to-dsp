from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts.check_ecl_native_clock import parse, pinned_baseline, report


class NativeClockTest(unittest.TestCase):
    def setUp(self):
        patches = (patch("scripts.check_ecl_native_clock.BLOCKS", 2),
                   patch("scripts.check_ecl_native_clock.PASSES", 1))
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def test_parser_rejects_missing_and_unordered_blocks(self):
        row = "0 0 300 250 0 0 000000000000000a"
        other = "0 1 500 400 0 0 000000000000000b"
        self.assertEqual(parse(row + "\n" + other)[-1], (500, 400, 0, 0, 11))
        for value in (row, other + "\n" + row, row + "\n" + row):
            with self.assertRaises(ValueError):
                parse(value)

    def test_counters_must_follow_same_probe_sequence(self):
        timed = [(300, 250, 0, 0, 10), (500, 400, 0, 0, 11)]
        counter = [(0, 0, 7, 11, 10), (0, 0, 13, 17, 11)]
        overhead = [(200, 123, 0, 0, 6), (200, 200, 0, 0, 6)]
        self.assertTrue(report(timed, counter, overhead, 48000)["passed"])
        with self.assertRaisesRegex(ValueError, "same state path"):
            report(timed, counter[::-1], overhead, 48000)
        overdue = [(300, 250, 0, 0, 10), (1_500_000, 1_499_000, 0, 0, 11)]
        evidence = report(overdue, counter, overhead, 48000)
        self.assertFalse(evidence["passed"])
        self.assertEqual(evidence["runs"][0]["cpu_miss_math_calls"], [30])

    def test_rejects_unpinned_baseline_before_building(self):
        with TemporaryDirectory() as folder, patch(
            "scripts.check_ecl_native_clock.subprocess.check_output", return_value=b"unverified C source"
        ):
            with self.assertRaisesRegex(ValueError, "pinned ECL baseline"):
                pinned_baseline(Path(folder))
            self.assertFalse(list(Path(folder).iterdir()))
