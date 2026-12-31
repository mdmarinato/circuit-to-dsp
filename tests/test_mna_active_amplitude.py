"""Continuous amplitude strata preserve physical-unit gates."""
from pathlib import Path
import shutil
import unittest

import numpy as np

from scripts import check_mna_active_amplitude as amplitude
from scripts import check_mna_active_conservation as active
from scripts.check_mna_native_render import series_nonimpulse_stimulus

ROOT=Path(__file__).resolve().parents[1]
WIDE=np.finfo(np.longdouble).eps<np.finfo(float).eps


class AmplitudeScopeTests(unittest.TestCase):
    def test_frozen_sections_and_full_continuous_stimulus(self):
        u=amplitude.stimulus()
        base=series_nonimpulse_stimulus()
        self.assertEqual(amplitude.GAINS,(1/16,1.,4.))
        self.assertEqual(len(u),12288)
        for i,gain in enumerate(amplitude.GAINS):
            np.testing.assert_array_equal(u[i*4096:(i+1)*4096],gain*base)
        self.assertLessEqual(np.max(abs(u)),.5)


@unittest.skipUnless(WIDE and (ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Wide reference, pinned Vult, Node and C++ required")
class AmplitudeNativeTests(unittest.TestCase):
    def test_follower_low_level_and_higher_scalar_floor(self):
        row=amplitude.evaluate(active.POPULATION[2])
        self.assertEqual(row["samples"],12288)
        raw=row["probes"]["node:raw"]["sections"]
        self.assertTrue(all(s["js_passed"] for s in raw))
        self.assertTrue(raw[0]["native_passed"])
        self.assertFalse(raw[-1]["native_passed"])
        self.assertTrue(raw[-1]["floor_exceeds_limit"])
        self.assertTrue(all(s["native_limit"]==1e-7 for s in raw))
        self.assertEqual([s["offset"] for s in raw],[0,4096,8192])
