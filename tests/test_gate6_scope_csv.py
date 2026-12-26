"""Exercise only numerical voltage fixtures, not captures or audio files."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from scripts.inspect_gate6_scope_csv import compare_loopback, inspect


class Gate6ScopeCsvTests(unittest.TestCase):
    F = 2000

    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name) / "scope.csv"
        t = np.arange(2601) / 200000 - 0.003
        a = 2 * np.pi * self.F * t
        vin = .05 + .40 * np.cos(a + 1.0)
        vout = -.03 + .20 * np.cos(a + 1.0 - np.pi / 3)
        vout[:450] += .21  # Discarded early transient.
        self.data = np.column_stack((t, vin, vout))

    def save(self, data=None, header="time_s,in_v,out_v"):
        np.savetxt(self.path, self.data if data is None else data, fmt="%.16g",
                   delimiter=",", header=header, comments="")

    def test_known_gain_phase_and_excluded_startup_via_cli(self):
        self.save()
        cmd = [sys.executable, "-m", "scripts.inspect_gate6_scope_csv",
               str(self.path), "--frequency-hz", str(self.F)]
        result = json.loads(subprocess.check_output(cmd, text=True, timeout=10))
        self.assertAlmostEqual(result["gain_db"], -6.0205999133, places=8)
        self.assertAlmostEqual(result["phase_deg"], -60, places=8)
        self.assertAlmostEqual(result["in_vpp"], .80, places=8)
        self.assertLess(max(result["residual_rms_v"].values()), 1e-12)
        self.assertEqual(result["csv_sha256"], hashlib.sha256(self.path.read_bytes()).hexdigest())
        self.assertEqual(result["acceptance"], "not_assessed")

    def test_relative_residual_distinguishes_wrong_frequency_from_correct_one(self):
        t = self.data[:, 0]
        a = 2 * np.pi * 1700 * t  # Wrong tone; leakage still yields a plausible gain.
        self.save(np.column_stack((t, .4 * np.cos(a), .2 * np.cos(a))))
        result = inspect(self.path, self.F)
        self.assertAlmostEqual(result["gain_db"], -6.0205999133, places=8)
        self.assertGreater(min(result["residual_to_fundamental_rms_pct"].values()), 500)
        self.assertEqual(result["acceptance"], "not_assessed")

    def test_relative_residual_is_independent_of_channel_scale_and_dc(self):
        t = self.data[:, 0]
        a = 2 * np.pi * self.F * t
        tone = np.cos(a) + .1 * np.sin(2 * a)
        self.save(np.column_stack((t, .1 * tone + .2, .4 * tone - .5)))
        result = inspect(self.path, self.F)
        for channel in ("in_v", "out_v"):
            self.assertAlmostEqual(result["residual_to_fundamental_rms_pct"][channel],
                                   10, delta=.02)

    def test_separate_loopback_preserves_raw_and_wraps_corrected_phase(self):
        loopback = self.path.with_name("loopback.csv")
        t = self.data[:, 0]
        a = 2 * np.pi * self.F * t
        vin = .4 * np.cos(a)
        # Fixture deliberately crosses the signed phase boundary.
        cal = .4 * 1.025 * np.cos(a + np.deg2rad(2))
        measured = .2 * 1.025 * np.cos(a + np.deg2rad(-179))
        self.save(np.column_stack((t, vin, measured)))
        np.savetxt(loopback, np.column_stack((t, vin, cal)), fmt="%.16g",
                   delimiter=",", header="time_s,in_v,out_v", comments="")
        cmd = [sys.executable, "-m", "scripts.inspect_gate6_scope_csv",
               str(self.path), "--frequency-hz", str(self.F), "--loopback", str(loopback)]
        result = json.loads(subprocess.check_output(cmd, text=True, timeout=10))
        self.assertAlmostEqual(result["capture"]["phase_deg"], -179, places=8)
        self.assertAlmostEqual(result["loopback"]["phase_deg"], 2, places=8)
        self.assertAlmostEqual(result["corrected_phase_deg"], 179, places=8)
        self.assertAlmostEqual(result["corrected_gain_db"], -6.0205999133, places=8)
        self.assertNotEqual(result["capture"]["csv_sha256"], result["loopback"]["csv_sha256"])
        self.assertEqual(result["acceptance"], "not_assessed")

    def test_loopback_rejects_reused_capture_or_malformed_input(self):
        self.save()
        loopback = self.path.with_name("loopback.csv")
        cmd = [sys.executable, "-m", "scripts.inspect_gate6_scope_csv",
               str(self.path), "--frequency-hz", str(self.F), "--loopback", str(loopback)]
        for raw, message in ((self.path.read_bytes(), "distinct acquisitions"),
                             (b"time_ms,in_v,out_v\n", "CSV header")):
            with self.subTest(message=message):
                loopback.write_bytes(raw)
                run = subprocess.run(cmd, text=True, capture_output=True, timeout=10)
                self.assertEqual(run.returncode, 1)
                self.assertEqual(run.stdout, "")
                self.assertIn(message, run.stderr)

    def test_loopback_rejects_copied_samples_with_reformatted_or_rebased_time(self):
        self.data[10, 2] = -0.0
        self.save()
        loopback = self.path.with_name("loopback.csv")
        text = self.path.read_text()
        for rebase in (False, True):
            with self.subTest(rebase=rebase):
                lines = [text.splitlines()[0]]
                for row in text.splitlines()[1:]:
                    t, vin, vout = map(float, row.split(","))
                    if rebase:
                        t += 1
                    lines.append(f"{t!r},{vin!r},{vout + 0.0!r}")
                loopback.write_bytes(("\r\n".join(lines) + "\r\n").encode())
                self.assertNotEqual(self.path.read_bytes(), loopback.read_bytes())
                with self.assertRaisesRegex(ValueError, "identical voltage samples"):
                    compare_loopback(self.path, loopback, self.F)

    def test_wrong_header_and_invalid_numbers(self):
        self.save(header="time_ms,in_v,out_v")
        with self.assertRaisesRegex(ValueError, "CSV header"):
            inspect(self.path, self.F)
        self.data[10, 2] = np.nan
        self.save()
        with self.assertRaisesRegex(ValueError, "nonfinite"):
            inspect(self.path, self.F)

    def test_drop_and_duplicate_both_rejected(self):
        for sample in (np.delete(self.data, 300, axis=0),
                       np.insert(self.data, 300, self.data[300], axis=0)):
            with self.subTest(rows=len(sample)):
                self.save(sample)
                with self.assertRaisesRegex(ValueError, "Time axis"):
                    inspect(self.path, self.F)

    def test_too_few_cycles_and_under_sampled(self):
        self.save(self.data[:1000])
        with self.assertRaisesRegex(ValueError, "20 measured cycles"):
            inspect(self.path, self.F)
        self.save(self.data[::2])
        with self.assertRaisesRegex(ValueError, "200 ksample/s"):
            inspect(self.path, self.F)

    def test_undefined_ratio_or_out_of_plan_frequency(self):
        self.data[:, 1] = .01
        self.save()
        with self.assertRaisesRegex(ValueError, "not measurable"):
            inspect(self.path, self.F)
        with self.assertRaisesRegex(ValueError, "declared bench point"):
            inspect(self.path, 2030)


if __name__ == "__main__":
    unittest.main()
