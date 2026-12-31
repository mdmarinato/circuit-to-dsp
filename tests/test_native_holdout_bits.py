"""Actual scalar bits and decimal-transport fault controls."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from scripts import check_native_holdout_bits as study
from scripts import check_native_adaptive_holdout as holdout
from scripts import check_native_holdout_output_feedback as output
from scripts import check_native_polyphase_host as native
from scripts import check_native_quantization_feedback as feedback


class ScalarBitsTests(unittest.TestCase):
    def test_decode_binary32_without_decimal_approximation(self):
        a,d,e,b=study.decode_capture("0.1000000015 0.1 3dcccccd\n-0 -0 80000000\n",2)
        self.assertNotEqual(a[0],e[0])
        self.assertEqual(e[0],float(np.float32(.1)))
        self.assertEqual(int(b[1]),0x80000000)
        self.assertTrue(np.signbit(e[1]))
        self.assertEqual(study.bits_hash(b),study.sha256(bytes.fromhex("cdcccc3d00000080")).hexdigest())

    def test_reject_bad_transport(self):
        for raw,count in (("0 0 00000001\n",1),("0 0 0000000\n",1),
                          ("0 0 00000000\n",2),("nan 0 7fc00000\n",1),
                          ("0 0 7f800000\n",1),("0 inf 00000000\n",1),
                          ("0 0 0x000000\n",1),("0 0 80000000\n",1)):
            with self.subTest(raw=raw,count=count),self.assertRaises(ValueError):
                study.decode_capture(raw,count)

    def test_actual_bits_match_historical_and_independent_replay(self):
        case=next(c for c in holdout.population() if c.name=="holdout_rlc_high_moderate:0")
        src=feedback.shaped_source(case,"L",384000,"prewarp","all")
        x=np.zeros(1024);x[0]=1.
        for mode in ("baseline","dc2","nyq1","dc2_high"):
            with native.native_executable(src,384000,harness=output.output_harness(mode)) as (exe,_):
                historical,d=output.native_capture(exe,x)
            with native.native_executable(src,384000,harness=study.bit_harness(mode)) as (exe,_):
                a,pre,e,b=study.capture(exe,x)
                partition=study.capture(exe,x,[1,1023])
            np.testing.assert_array_equal(historical,a);np.testing.assert_array_equal(d,pre)
            self.assertTrue(all(np.array_equal(v,w) for v,w in zip((a,pre,e,b),partition,strict=True)))
            study.require_replay(mode,pre,b)
            self.assertTrue(study.corrupted_bits_control(mode,a,pre,b)["replay_refused"])
            self.assertGreater(float(np.max(abs(a-e))),0.)
            with self.assertRaises(ValueError):
                study.require_replay(mode,pre,b^np.uint32(1))

    def test_spectral_transport_closure(self):
        d=np.array([.1,.2,-.05,.01])
        e=d.astype(np.float32).astype(float)
        a=np.array([float(format(v,".10g")) for v in e])
        f=np.array([20.,1000.,19000.])
        theory=study.direct.dtft(d,f,48000)
        r=study.residual_metrics(a,d,e,theory,f)
        self.assertLess(r["closure_ratio"],1.)
        self.assertGreater(r["peak_actual_quantization"],0.)
        self.assertGreater(r["peak_decimal_transport"],0.)
        for w in r["worst"]:
            v={k:complex(*p) for k,p in w["spectra"].items()}
            self.assertLess(abs(v["A"]-v["D"]-v["E_minus_D"]-v["A_minus_E"]),1e-12)

    def test_hash_rejects_unknown_report(self):
        with TemporaryDirectory() as t:
            p=Path(t)/"bad.json";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Frozen report hash"):
                study.exact_history(p,p,p,p)
