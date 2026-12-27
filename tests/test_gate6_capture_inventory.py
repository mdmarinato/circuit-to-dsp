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

    def test_opt_in_content_preflight_finds_short_ac_and_steps(self):
        from unittest.mock import patch
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            short_ac, short_step, control = capture_names()[0], "step-r1.csv", capture_names()[-1]
            (path / short_ac).write_bytes(b"time_s,in_v,out_v\n0,0,0\n0.000005,1,1\n0.000010,0,0\n")
            (path / short_step).write_bytes(b"time_s,in_v,out_v\n0,0,0\n0.000001,1,0\n0.000002,1,1\n")
            (path / control).write_bytes(b"time_s,in_v,out_v\n0,0,0\n0.000001,2,0\n0.000002,2,1\n")
            old = inventory(path)
            self.assertEqual(old["present_with_csv_header_count"], 3)
            self.assertNotIn("capture_preflight", old)
            report = inventory(path, check_samples=True)
            results = report["capture_preflight"]
            self.assertFalse(results["all_required_trials_readable"])
            self.assertEqual(results["checked"], 3)
            self.assertIn("20 cycles", results["invalid"][short_ac])
            self.assertIn("2 ms before", results["invalid"][short_step])
            self.assertIn("20 cycles", results["invalid"][control])
            self.assertEqual(report["acceptance"], "not_assessed")
            # Reject a check against different bytes even when the parser succeeds.
            with patch("scripts.inspect_gate6_scope_csv.read_scope_capture",
                       return_value=(b"changed", None, None, None, 1.0, 200000.0)):
                report = inventory(path, check_samples=True)
            self.assertIn("changed", report["capture_preflight"]["invalid"][short_ac])

    def test_sample_preflight_flags_rebased_copies_not_different_trials(self):
        from unittest.mock import patch
        import numpy as np

        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            a, b, c = capture_names()[:3]
            t = np.arange(40002) / 200000
            vin = .2 * np.cos(200 * np.pi * t)
            vout = .5 * vin
            vout[0] = -0.0
            copy = vout + 0.0
            changed = copy.copy()
            changed[-1] += 0.00001
            for name, axis, out in ((a, t, vout), (b, t + 2, copy), (c, t, changed)):
                np.savetxt(directory / name, np.column_stack((axis, vin, out)),
                           fmt="%.17g", delimiter=",", header="time_s,in_v,out_v", comments="")
            # Focus this check on a complete subset of the three declared repeats.
            with patch("scripts.check_gate6_capture_inventory.capture_names", return_value=(a, b, c)):
                report = inventory(directory, check_samples=True)
            self.assertTrue(report["required_trial_files_complete"])
            self.assertEqual(report["duplicate_bytes"], [])
            preflight = report["capture_preflight"]
            self.assertEqual(preflight["duplicate_voltage_samples"], [[a, b]])
            self.assertFalse(preflight["all_required_trials_readable"])
            self.assertEqual(set(preflight["readable"]), {a, b, c})
            self.assertNotEqual(preflight["readable"][a]["voltage_samples_sha256"],
                                preflight["readable"][c]["voltage_samples_sha256"])
            self.assertEqual(report["acceptance"], "not_assessed")

    def test_ac_preflight_uses_allowed_frequency_band_without_claiming_fit(self):
        from scripts.check_gate6_capture_inventory import check_capture_samples
        from unittest.mock import patch
        raw = b"mock"
        digest = sha256(raw).hexdigest()
        name = "ac-100hz-800mvpp-r2.csv"
        with patch("scripts.inspect_gate6_scope_csv.read_scope_capture",
                   return_value=(raw, (1, 2, 3), (1, 2, 3), (2, 3, 4), .1995, 200000.0)):
            report = check_capture_samples(Path(name), digest)
        self.assertEqual(report["nominal_frequency_hz"], 100)
        self.assertEqual(report["status"], "inspect_with_measured_frequency")
        self.assertNotIn("gain_db", report)
