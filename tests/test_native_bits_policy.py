"""Frozen exact-bit policy, factor-4 capture and oriented conservation controls."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from scripts import check_native_bits_policy as policy
from scripts import check_native_holdout_bits as bits
from scripts import check_native_holdout_output_feedback as output
from scripts import check_native_polyphase_host as native
from scripts import check_native_quantization_feedback as feedback


class BitsPolicyTests(unittest.TestCase):
    def test_fixed_observation_policy(self):
        for obs in ("C","R","L"):
            self.assertEqual(policy.choice(obs,"baseline"),"baseline")
            self.assertEqual(policy.choice(obs,"policy"),"nyq1" if obs=="C" else "baseline")
        for obs,strategy in (("current","policy"),("C","adaptive")):
            with self.assertRaises(ValueError):
                policy.choice(obs,strategy)

    def test_factor_four_actual_unchanged_baseline_and_policy(self):
        c=policy.rates.population()[0]
        src=feedback.shaped_source(c,"C",192000,"ordinary","all")
        x=np.zeros(512);x[0]=1.
        old=[]
        for mode in ("baseline","nyq1"):
            with native.native_executable(src,192000,harness=output.output_harness(mode,4)) as (exe,_):
                a,d=output.native_capture(exe,x)
            with native.native_executable(src,192000,harness=bits.bit_harness(mode,4)) as (exe,_):
                aa,dd,e,b=bits.capture(exe,x)
            np.testing.assert_array_equal(a,aa);np.testing.assert_array_equal(d,dd)
            bits.require_replay(mode,dd,b)
            old.append(dd)
        np.testing.assert_array_equal(*old)
        with self.assertRaises(ValueError):
            bits.bit_harness("baseline",2)

    def test_conservation_and_omission(self):
        x=np.zeros(512);x[0]=1.
        wire=policy.poly.decimate(policy.poly.interpolate(x,4),4)
        traces={o:{"impulse":{k:wire*scale for k in ("J","C","S","N")}}
                for o,scale in (("C",.4),("R",.6))}
        result=policy.sum_witness(traces,("C","R"),"impulse",192000)
        self.assertTrue(result["qualified"])
        self.assertTrue(all(r["omission_error"]>r["bound"] for r in result["rows"].values()))
        traces["R"]["impulse"]["N"]*=.99
        self.assertFalse(policy.sum_witness(traces,("C","R"),"impulse",192000)["qualified"])

    def test_guarded_deck_cannot_enter_native_measurement(self):
        c=next(c for c in policy.holdout.population() if c.name=="holdout_rc_slow_tail:0")
        old={"selection":[192000,"ordinary"],"original_qualified":False,"alternative_qualified":False,
             "outputs":[{"output":o,"reason":"Physical state pole exceeds original margin."} for o in c.outputs]}
        with patch.object(policy,"measure_output",side_effect=AssertionError("guard bypass")):
            r=policy.measure_deck(c,old,None,None,{},False)
        self.assertEqual(r["status"],"guarded")
        self.assertEqual(len(r["outputs"]),2)

    def test_frozen_input_hash(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"bad.json";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Frozen report hash"):
                policy.load_prior(p,p,p,p,p)
