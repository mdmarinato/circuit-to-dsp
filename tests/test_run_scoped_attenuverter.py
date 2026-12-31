from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import json
import numpy as np
from scripts.run_scoped_attenuverter import parse_input,run,MAX_FRAMES

class RunScopedAttenuverterTests(TestCase):
    def test_explicit_numeric_two_input_data(self):
        self.assertEqual(parse_input(b"in1,in2\n.1,-.1\n",48000).tolist(),[[.1,-.1]])
        for data in (b"in1,in2\n",b"in1\n0\n",b"in1,in2\n0,0,0\n",b"in1,in2\n0,nan\n",
                     b"in1,in2\n0,.100001\n",b"in1,in2\n0, 0\n",b"in1,in2\n0,1e999\n",
                     b"in1,in2\n0,0\n"*(2),b"in1,in2\n"+b"0,0\n"*(MAX_FRAMES+1)):
            with self.assertRaises(ValueError):parse_input(data,48000)
        with self.assertRaises(ValueError):parse_input(b"in1,in2\n0,0\n",44100)

    def test_actual_two_output_run_and_disconnected_input(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);inp=root/"input.csv";out=root/"out"
            # J3 disconnected, independent input 2 must be ignored; J1 patched.
            data=b"in1,in2\n0,.05\n"+b"0,0\n"*255;inp.write_bytes(data)
            m=run(12,(True,False,True),(.1,.9),48000,inp,out)
            self.assertEqual(m,json.loads((out/"report.json").read_text()))
            self.assertEqual(m["input_sha256"],sha256(data).hexdigest())
            self.assertEqual(m["output_sha256"],sha256((out/"output.csv").read_bytes()).hexdigest())
            y=np.loadtxt(out/"output.csv",delimiter=",",skiprows=1)
            self.assertEqual(y.shape,(256,2));self.assertTrue(np.all(y==0));self.assertEqual(m["latency_samples"],64)
            self.assertTrue(m["AC_deviation_only"]);self.assertFalse(m["DC_offset_qualified"])
            inp.write_text("in1,in2\n.11,0\n")
            with self.assertRaises(ValueError):run(12,(True,False,True),(.1,.9),48000,inp,root/"bad")
            self.assertFalse((root/"bad").exists())
