"""Shared raw double transport and actual ABI query parsing safeguards."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np

from scripts import check_native_shared_binary64 as study
from scripts import check_native_64bit_capability as capability

class SharedBinary64Tests(unittest.TestCase):
    def test_shared_binary64_raw_layout(self):
        raw=np.array([[1.,-0.],[2.+2**-51,3.]],dtype="<f8")
        y=study.decode(raw.tobytes(),2,2)
        self.assertEqual(y.tobytes(),raw.T.copy().tobytes())
        with self.assertRaises(ValueError):study.decode(raw.tobytes()[:-1],2,2)

    def test_actual_shared_equals_scalar_binary64(self):
        c=next(c for c in study.scalar.planner.population() if c.name=="holdout2_rc_high:0")
        rate=192000;mode="prewarp";x=np.zeros(512);x[0]=1.
        src=study.shared.shared_source(c,rate,mode)
        with study.native.native_executable(src,rate,harness=study.shared64_harness(4,2)) as (exe,_):
            y=study.capture(exe,x,4,2);part=study.capture(exe,x,4,2,[1,511])
        self.assertEqual(y.tobytes(),part.tobytes())
        for i,o in enumerate(c.outputs):
            source=study.feedback.shaped_source(c,o,rate,mode,"all")
            with study.native.native_executable(source,rate,harness=study.scalar64.binary64_harness(4)) as (exe,_):
                single=study.scalar64.capture(exe,x)
            self.assertEqual(y[i].tobytes(),single.tobytes())

    def test_capability_query_parse_does_not_assume_64(self):
        a=capability.parse("input 1 1 0\noutput 3 1 0\n","clap",3)
        self.assertFalse(a["supports64"]);self.assertFalse(a["processing_attempted"])
        self.assertTrue(capability.parse("input 1 3 1\noutput 3 3 1\n","clap",3)["supports64"])
        with self.assertRaises(ValueError):capability.parse("input 1 1 1\noutput 3 1 0\n","clap",3)
        b=capability.parse("input 1\noutput 3\nsample32 0 1\nsample64 3 0\n","vst3",3)
        self.assertTrue(b["sample32"]["supported"]);self.assertFalse(b["supports64"])
        with self.assertRaises(ValueError):capability.parse("input 1\noutput 3\nsample32 0 1\nsample64 3 1\n","vst3",3)

    def test_frozen_report_hash(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"bad";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Frozen report hash"):study.load_prior(p,p)
