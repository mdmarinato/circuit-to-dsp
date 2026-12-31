"""Frozen wider bounded candidate and exact prefix controls."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest
import numpy as np

from scripts import check_native_bounded_wider as study

class WiderBoundedTests(unittest.TestCase):
    def test_frozen_smallest_cap(self):
        self.assertEqual(study.CHOSEN,"70n_carry")
        self.assertEqual(study.bounded.VARIANTS[study.CHOSEN],(7e-8,"carry"))
        with TemporaryDirectory() as d:
            p=Path(d)/"bad";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Frozen report hash"):study.load_prior(p,p,p,p)

    def test_guard_refused_deck_cannot_compile(self):
        c=next(c for c in study.scalar.planner.population() if c.name=="holdout2_rc_slow:0")
        old={"outputs":[{"output":"C"},{"output":"R"}]}
        with patch.object(study,"measure_lane",side_effect=AssertionError("guard bypass")):
            r=study.measure_deck(c,{"selection":None},old,{}, {})
        self.assertEqual(r["status"],"prediction_refused")

    def test_actual_bounded_prefix_and_state(self):
        c=study.scalar.planner.population()[1];source=study.feedback.shaped_source(c,"C",192000,"ordinary","all")
        x=np.zeros(512);x[0]=1.;y=np.zeros(1024);y[0]=1.
        with study.native.native_executable(source,192000,harness=study.bounded.bounded_harness("nyq1",4,7e-8,"carry")) as (exe,_):
            a=study.bounded.capture(exe,x);b=study.bounded.capture(exe,y)
        for left,right in zip(a,b,strict=True):np.testing.assert_array_equal(left,right[:len(left)])
        self.assertTrue(study.bounded.replay_matches(a,"nyq1",7e-8,"carry"))
        self.assertTrue(study.bounded.replay_matches(b,"nyq1",7e-8,"carry"))
