"""Frozen second-cohort shared sustained diagnostics."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

import numpy as np
from scripts import check_native_second_holdout_shared as study
from scripts import check_native_shared_bits_policy as shared_bits


class SecondHoldoutSharedTests(unittest.TestCase):
    def test_new_stimuli_are_frozen_binary32_technical_signals(self):
        rows=study.new_inputs()
        self.assertEqual(tuple(rows),study.SUSTAINED)
        for x in rows.values():np.testing.assert_array_equal(x,x.astype(np.float32).astype(float))
        self.assertLess(np.max(abs(rows["multitone_0.08"])),np.max(abs(rows["multitone_0.8"])))

    def test_conservation_with_actual_sustained_input(self):
        x=study.new_inputs()["multitone_0.08"]
        wire=study.poly.decimate(study.poly.interpolate(x,4),4)
        traces={o:{"multitone_0.08":{k:wire*v for k in ("J","C","S","N")}} for o,v in (("C",.3),("R",.7))}
        r=study.sum_stimulus(traces,("C","R"),"multitone_0.08",x,192000)
        self.assertTrue(r["qualified"])
        traces["R"]["multitone_0.08"]["N"]*=.99
        self.assertFalse(study.sum_stimulus(traces,("C","R"),"multitone_0.08",x,192000)["qualified"])

    def test_hash_and_guard_no_measurement(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"bad";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Frozen report hash"):study.load_prior(p,p)
        c=next(c for c in study.scalar.planner.population() if c.name=="holdout2_rc_slow:0")
        with patch.object(study,"measured_references",side_effect=AssertionError("guard bypass")):
            r=study.measure(c,{"selection":None},{"outputs":[]})
        self.assertEqual(r["status"],"prediction_refused")

    def test_actual_shared_stimulus_partition(self):
        c=study.scalar.planner.population()[1];rate=192000;mode="ordinary"
        source=study.shared.shared_source(c,rate,mode);x=study.new_inputs()["multitone_0.08"][:512]
        with study.native.native_executable(source,rate,harness=shared_bits.shared_bit_harness(4,2,"policy")) as (exe,_):
            raw=shared_bits.capture(exe,x,4,2)
            state=study.capture_state(exe,x,4,2,raw)
        self.assertTrue(state["partition_equal"]);self.assertTrue(state["fresh_equal"])
        for i,o in enumerate(c.outputs):
            a,d,e,b=raw[i];study.bits.require_replay(study.policy.choice(o,"policy"),d,b)
