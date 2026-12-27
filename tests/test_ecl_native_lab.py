import ctypes as c
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from scripts.check_ecl_native_lab import State, clock_summary, compile_lab, pointer, verify_stream


class NativeECLTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"), "C compiler unavailable")
    def test_reset_partition_and_invalid_arguments(self):
        with TemporaryDirectory() as folder:
            native = compile_lab(Path(folder))
            for stored in (0, 1):
                samples = verify_stream(native, 44100, stored)
                self.assertEqual(samples.shape, (26460, 3))
                self.assertTrue(np.isfinite(samples).all())
            state = State()
            buffer = np.full((1, 3), 123.)
            self.assertTrue(native.ecl_reset(c.byref(state), 48000, 1))
            before = state.tank, state.current, state.rate
            self.assertFalse(native.ecl_reset(c.byref(state), 16000, 1))
            self.assertFalse(native.ecl_reset(c.byref(state), 48000, -1))
            self.assertFalse(native.ecl_process(c.byref(state), pointer(buffer), 60001))
            self.assertFalse(native.ecl_process(c.byref(state), None, 1))
            self.assertEqual((state.tank, state.current, state.rate), before)
            np.testing.assert_array_equal(buffer, np.full((1, 3), 123.))

    def test_clock_counts_every_deadline_miss(self):
        summary = clock_summary([1, 5, 6, 10010], 5)
        self.assertEqual(summary["misses"], 2)
        self.assertEqual(summary["max_us"], 10.01)
        self.assertGreater(summary["p999_us"], 9.)
