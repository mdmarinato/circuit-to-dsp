"""Numerical voltage controls for the step reader, not physical captures."""

import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from scripts.inspect_gate6_scope_step import inspect_step


class Gate6ScopeStepTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name) / "step.csv"
        time = np.arange(14001) * .5e-6 - .0025
        vin = -.025 + .4 * np.clip((time + .000040) / .000080, 0, 1)
        vout = .10 + .32 * -np.expm1(-np.maximum(time - .000020, 0) / .0001)
        self.data = np.column_stack((time, vin, vout))

    def save(self, data=None):
        np.savetxt(self.path, self.data if data is None else data, fmt="%.16g",
                   delimiter=",", header="time_s,in_v,out_v", comments="")

    def test_cli_recovers_offset_independent_ratio_and_rise(self):
        self.save()
        command = [sys.executable, "-m", "scripts.inspect_gate6_scope_step", str(self.path)]
        result = json.loads(subprocess.check_output(command, text=True, timeout=10))
        self.assertAlmostEqual(result["in_step_midpoint_s"], 0, places=12)
        self.assertAlmostEqual(result["final_ratio"], .8, places=10)
        self.assertAlmostEqual(result["out_rise_time_10_90_s"], .0001 * math.log(9), delta=1e-8)
        self.assertEqual(result["csv_sha256"], hashlib.sha256(self.path.read_bytes()).hexdigest())
        self.assertEqual(result["acceptance"], "not_assessed")

    def test_rejects_missing_or_undersampled_data(self):
        self.save(self.data[::3])
        with self.assertRaisesRegex(ValueError, "1 Msample/s"):
            inspect_step(self.path)
        self.save(np.delete(self.data, 100, axis=0))
        with self.assertRaisesRegex(ValueError, "uniform"):
            inspect_step(self.path)

    def test_rejects_off_center_edge_even_with_sufficient_total_span(self):
        self.save(self.data[2000:])
        # Extend the post-edge plateau to preserve the 6 ms total span.
        with self.path.open("a") as f:
            for j in range(1, 2001):
                t, vin, vout = self.data[-1]
                f.write(f"{t + j * .5e-6:.16g},{vin:.16g},{vout:.16g}\n")
        with self.assertRaisesRegex(ValueError, "2 ms before and 4 ms after"):
            inspect_step(self.path)

    def test_rejects_inverted_and_repeated_edges(self):
        inverted = self.data.copy()
        inverted[:, 2] *= -1
        self.save(inverted)
        with self.assertRaisesRegex(ValueError, "positive voltage step"):
            inspect_step(self.path)
        glitch = self.data.copy()
        glitch[7500:7600, 2] = .1
        self.save(glitch)
        with self.assertRaisesRegex(ValueError, "one rising 10% crossing"):
            inspect_step(self.path)


if __name__ == "__main__":
    unittest.main()
