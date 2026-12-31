"""Actual second holdout plan, independent precision and state gate controls."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

import numpy as np

from scripts import check_native_guard_horizon_holdout as study

class GuardHorizonHoldoutTests(unittest.TestCase):
    def test_hash_and_guard_blocks_no_native_compile(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"bad.json";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Frozen report hash"):study.load_plan(p)
        c=next(c for c in study.planner.population() if c.name=="holdout2_rc_slow:0")
        with patch.object(study,"measure_output",side_effect=AssertionError("guard bypass")):
            row=study.measure_deck(c,{"selection":None})
        self.assertEqual(row["status"],"prediction_refused")
        self.assertEqual(len(row["outputs"]),2)

    def test_horizon_zero_extension(self):
        a=study.inputs_for({"horizon":{"selected_samples":16384}})
        self.assertEqual(len(a["impulse"]),8192)
        self.assertEqual(len(a["extended"]),16384)
        np.testing.assert_array_equal(a["impulse"],a["extended"][:8192])
        self.assertEqual(np.count_nonzero(a["extended"]),1)
        self.assertNotIn("extended",study.inputs_for({"horizon":{"selected_samples":8192}}))

    def test_precision_gate_independent_of_reference_choice(self):
        m={"diagnostic_waveform_ok":True,"original_waveform_ok":False,"diagnostic_frequency_ok":True,"nominal_ok":True}
        ref={"precision_ok":True,"spectral_ok":True}
        self.assertTrue(study.qualification(m,ref,"diagnostic"))
        self.assertFalse(study.qualification(m,ref,"original"))
        self.assertFalse(study.qualification(m,{"precision_ok":True,"spectral_ok":False},"diagnostic"))

    def test_actual_short_scalar_bits_and_reference_repeat(self):
        c=study.planner.population()[1];x=np.zeros(256);x[0]=1.
        non=study.direct.series_nonimpulse_stimulus()[:512]
        ref=study.direct.nominal_reference(c)
        row,_=study.measure_output(c,"C",192000,"ordinary",{"impulse":x,"nonimpulse":non},ref)
        self.assertEqual(row["status"],"measured")
        self.assertIn("nyq1",row["variants"])
        self.assertTrue(row["precision"]["impulse"]["precision_ok"])
        for v in row["variants"].values():
            self.assertTrue(v["stimuli"]["impulse"]["bit_negative"]["replay_refused"])
            self.assertTrue(v["state"]["partition_equal"])
            self.assertTrue(v["state"]["fresh_equal"])
