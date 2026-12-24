"""Compile an authored zero-input rounding counterexample, never production DSP."""
from fractions import Fraction
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest

PROBE = Path(__file__).resolve().parents[1] / "fixtures/solver/binary32_zero_input_probe.c"


def nearest_grid(quantity):
    """Exact nearest point on a positive integer grid; ties prefer even."""
    low = quantity.numerator // quantity.denominator
    distance = quantity - low
    if distance > Fraction(1, 2) or (distance == Fraction(1, 2) and low % 2):
        return low + 1
    return low


class Binary32ZeroInput(unittest.TestCase):
    def test_native_c99_against_fraction_grid(self):
        compiler = shlex.split(os.environ.get("CC", "cc"))
        if not compiler or shutil.which(compiler[0]) is None:
            self.skipTest("C99 compiler unavailable; native rounding is unverified.")
        with tempfile.TemporaryDirectory() as tmp:
            program = Path(tmp) / "probe"
            subprocess.run([*compiler, "-std=c99", "-O2", "-ffp-contract=off",
                            "-fno-fast-math", str(PROBE), "-o", str(program), "-lm"], check=True)
            run = subprocess.run([str(program)], capture_output=True, text=True, check=False)
            if run.returncode == 77:
                self.skipTest(run.stderr.strip())
            self.assertEqual(0, run.returncode, run.stderr)
        observed = {}
        for row in run.stdout.splitlines():
            seed, k, n, bits = row.split()
            key = int(seed, 16), int(k), int(n)
            self.assertNotIn(key, observed)
            observed[key] = int(bits, 16)
        self.assertEqual(4356, len(observed))
        for sign in (0, 1 << 31):
            for seed in range(33):
                for k in (2, 3):
                    units = seed
                    coefficient = Fraction(k, 4)
                    # State stays in the subnormal grid of 2^-149 units.
                    self.assertLessEqual(abs(coefficient), 1)
                    for n in range(33):
                        self.assertEqual(sign | units, observed[(sign | seed, k, n)])
                        units = nearest_grid(units * coefficient)

        # Stable exact polynomial z(z - 3/4), but both seeded bit patterns
        # are fixed points of this rounded zero-input realization.
        self.assertEqual(1, observed[(1, 3, 32)])
        self.assertEqual(2, observed[(2, 3, 32)])
        self.assertEqual(0, observed[(1, 2, 1)])
        self.assertEqual(2, observed[(3, 2, 1)])  # halfway: ties to even
        self.assertLess(Fraction(3, 4) ** 32, 1)
