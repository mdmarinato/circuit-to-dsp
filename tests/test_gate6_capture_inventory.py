from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts.check_gate6_capture_inventory import capture_names, inventory


class CaptureInventoryTest(TestCase):
    def test_exact_trial_matrix(self):
        expected = {f"ac-{f}hz-{v}mvpp-r{r}.csv"
                    for f in (100, 300, 700, 1100, 1600, 2000, 2500, 3000)
                    for v in (200, 800) for r in (1, 2, 3)}
        expected |= {"step-r1.csv", "step-r2.csv", "step-r3.csv", "no-load-100hz.csv"}
        self.assertEqual(set(capture_names()), expected)
        self.assertEqual(len(capture_names()), 52)

    def test_file_completeness_is_not_a_physical_pass(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for n, name in enumerate(capture_names()):
                # One row is enough for inventory, not for waveform analysis.
                (directory / name).write_bytes(f"time_s,in_v,out_v\r\n0,{n},0\r\n".encode())
            (directory / "loopback-100hz.csv").touch()
            report = inventory(directory)
            self.assertTrue(report["required_trial_files_complete"])
            self.assertEqual(report["acceptance"], "not_assessed")
            self.assertEqual(report["other_csvs_not_assessed"], ["loopback-100hz.csv"])
            name = capture_names()[0]
            self.assertEqual(report["present"][name]["sha256"],
                             sha256((directory / name).read_bytes()).hexdigest())

    def test_duplicate_missing_and_malformed_trials_remain_distinct(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            a, b, bad, empty, missing, alias, nominal, no_load = capture_names()[:7] + capture_names()[-1:]
            payload = b"time_s,in_v,out_v\n0,1,0\n"
            for name in (a, b):
                (directory / name).write_bytes(payload)
            (directory / bad).write_bytes(b"Time,CH1,CH2\n0,1,0\n")
            (directory / empty).write_bytes(b"time_s,in_v,out_v\n")
            (directory / alias).symlink_to(directory / missing)
            report = inventory(directory)
            self.assertFalse(report["required_trial_files_complete"])
            self.assertEqual(report["duplicate_bytes"], [[a, b]])
            self.assertEqual(set(report["invalid"]), {bad, empty, alias})
            self.assertTrue({missing, nominal, no_load} <= set(report["missing"]))
