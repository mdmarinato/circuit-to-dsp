"""Fixed new amplitude population and cap-impossible witness controls."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np

from scripts import check_native_bounded_amplitude_sweep as study

class BoundedAmplitudeSweepTests(unittest.TestCase):
    def test_frozen_technical_f32_inputs_and_population(self):
        self.assertEqual(study.AMPLITUDES,(.02,.2,.4,1.,1.6,2.))
        self.assertEqual(len(study.NAMES),4)
        cases=[c for c in study.scalar.planner.population() if c.name in study.NAMES]
        self.assertEqual(sum(len(c.outputs) for c in cases)*len(study.AMPLITUDES),66)
        rows=study.stimuli();self.assertEqual(len(rows),6)
        for v in rows.values():np.testing.assert_array_equal(v,v.astype(np.float32).astype(float))
        self.assertGreater(np.max(abs(rows["multitone_2"])),np.max(abs(rows["multitone_0.02"])))

    def test_frozen_hash(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"bad";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Frozen report hash"):study.load_plan(p,p)

    def test_cap_refusal_does_not_substitute_absolute_gate(self):
        d=np.array([2.+2**-23,1.+2**-24,.04])
        b,z,flags=study.bounded.replay(d,"baseline",7e-8,"carry")
        self.assertTrue(flags[0,2]);self.assertFalse(flags[1,2])
        e=b.view(np.float32).astype(float)
        r,_=study.peak.layers(e,d,{"C":d,"S":d,"J":d},b)
        self.assertEqual(r["joint_intersection"]["impossible"],1)
        self.assertGreater(r["peaks"]["E_minus_S"]["max_abs"],1e-7)
