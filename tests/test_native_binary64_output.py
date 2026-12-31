"""Exact raw binary64 return, prior D identity and negative controls."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np

from scripts import check_native_binary64_output as study

class Binary64OutputTests(unittest.TestCase):
    def test_endian_raw_decode_and_bit_control(self):
        x=np.array([0.,-0.,1.+2**-52,-3.5],dtype="<f8")
        y=study.decode(x.tobytes(),len(x));self.assertEqual(x.tobytes(),y.tobytes())
        self.assertTrue(study.bit_control(y,study.direct.trace_hash(x))["refused"])
        with self.assertRaises(ValueError):study.decode(x.tobytes()[:-1],len(x))
        with self.assertRaises(ValueError):study.decode(np.array([np.inf],dtype="<f8").tobytes(),1)
        with self.assertRaisesRegex(ValueError,"bits differ"):study.bit_control(y,"0"*64)

    def test_actual_double_return_exact_prior_D(self):
        c=study.scalar.planner.population()[0];r=192000;mode="ordinary";src=study.feedback.shaped_source(c,"C",r,mode,"all")
        x=np.zeros(512);x[0]=1.
        with study.native.native_executable(src,r,harness=study.bits.bit_harness("nyq1",4)) as (exe,identity):
            a,d,e,b=study.bits.capture(exe,x)
        with study.native.native_executable(src,r,harness=study.binary64_harness(4)) as (exe,other):
            y=study.capture(exe,x);part=study.capture(exe,x,[1,511]);fresh=study.capture(exe,x)
        self.assertEqual(y.tobytes(),d.tobytes());self.assertEqual(y.tobytes(),part.tobytes());self.assertEqual(y.tobytes(),fresh.tobytes())
        for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256","compiler"):self.assertEqual(identity[k],other[k])

    def test_frozen_reports_hash_guard(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"bad";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Frozen report hash"):study.load_prior(p,p,p,p)
