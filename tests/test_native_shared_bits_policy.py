"""Actual shared binary32 policy and strict per-lane capture."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from scripts import check_native_shared_bits_policy as study
from scripts import check_native_holdout_bits as bits
from scripts import check_native_bits_policy as policy
from scripts import check_native_shared_observations as shared
from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_polyphase_host as native


class SharedBitsTests(unittest.TestCase):
    def test_strict_lane_decode(self):
        lanes=study.decode_shared("0.1000000015 0.1 3dcccccd -0 -0 80000000\n",1,2)
        self.assertEqual(len(lanes),2)
        self.assertEqual(int(lanes[0][3][0]),0x3dcccccd)
        self.assertEqual(int(lanes[1][3][0]),0x80000000)
        for bad in ("0 0 00000000","0 0 00000000 0 0 00000001","0 0 00000000 0 0 00000000\n0 0 00000000"):
            with self.subTest(raw=bad),self.assertRaises(ValueError):
                study.decode_shared(bad,1,2)

    def test_actual_rc_and_prewarped_rlc_lane_identity(self):
        cases=[(policy.rates.population()[0],192000,"ordinary"),
               (next(c for c in policy.holdout.population() if c.name=="holdout_rlc_high_moderate:0"),384000,"prewarp")]
        x=np.zeros(256);x[0]=1.
        for c,rate,mode in cases:
            f=rate//48000;n=len(c.outputs);src=shared.shared_source(c,rate,mode)
            if mode=="ordinary":self.assertEqual(src,shared.shared_source(c,rate))
            for strategy in policy.STRATEGIES:
                with native.native_executable(src,rate,harness=study.shared_bit_harness(f,n,strategy)) as (exe,_):
                    a=study.capture(exe,x,f,n);part=study.capture(exe,x,f,n,[1,255])
                self.assertTrue(study.equal_capture(a,part))
                for i,o in enumerate(c.outputs):
                    variant=policy.choice(o,strategy);scalar=feedback.shaped_source(c,o,rate,mode,"all")
                    with native.native_executable(scalar,rate,harness=bits.bit_harness(variant,f)) as (exe,_):
                        expected=bits.capture(exe,x)
                    for left,right in zip(a[i],expected,strict=True):
                        np.testing.assert_array_equal(left,right)
                    bits.require_replay(variant,a[i][1],a[i][3])
                    self.assertNotEqual(bits.bits_hash(a[i][3]),bits.bits_hash(a[(i+1)%n][3]))

    def test_strategy_refuses_bad_selection(self):
        with self.assertRaises(ValueError):
            study.shared_bit_harness(8,3,"adaptive")
        with self.assertRaises(ValueError):
            shared.shared_source(policy.rates.population()[0],192000,"custom")

    def test_frozen_priors(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"bad";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Frozen report hash"):
                study.load_wider(p,p,p,p,p,p)
