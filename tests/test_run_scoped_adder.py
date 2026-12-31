import csv
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import numpy as np
from scripts.run_scoped_adder import parse_input,run,INPUT_HEADER


class ScopedAdderRunnerTests(TestCase):
    def test_input_refuses_implicit_mono_nonfinite_or_bad_rate(self):
        header=b"in1,in2,in3,in4,in5,in6\n"
        for data,rate in ((header+b"0,0,0,0,0,0\n",44100),
                          (b"in1\n0\n",48000),(header+b"0,0,0,0,0\n",48000),
                          (header+b"0,0,0,0,nan,0\n",48000),
                          (header+b"0,0,0,0,0,1e999\n",48000),
                          (header+b"0,0,0,0,0,.100001\n",48000)):
            with self.assertRaises(ValueError):parse_input(data,rate)

    def test_real_trusted_host_six_input_route_output_and_no_partial(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/"input.csv"
            x=np.zeros((512,6));x[0,4]=.1
            with p.open("w",newline="") as f:
                w=csv.writer(f);w.writerow(INPUT_HEADER);w.writerows(x)
            dest=root/"new";result=run(12,(470,5600,100000),48000,p,dest)
            y=np.loadtxt(dest/"output.csv",delimiter=",",skiprows=1)
            self.assertEqual(y.shape,(512,2))
            self.assertTrue(np.all(y[:,0]==0))
            self.assertGreater(np.max(abs(y[:,1])),.001)
            self.assertEqual(result["input_sha256"],sha256(p.read_bytes()).hexdigest())
            self.assertEqual(result["output_sha256"],sha256((dest/"output.csv").read_bytes()).hexdigest())
            self.assertEqual(json.loads((dest/"report.json").read_text()),result)
            self.assertFalse(result["whole_circuit_DSP_qualified"])
            second=root/"second";run(12,(470,5600,100000),48000,p,second)
            self.assertEqual((dest/"output.csv").read_bytes(),(second/"output.csv").read_bytes())
            with self.assertRaisesRegex(ValueError,"new destination"):run(12,(470,5600,100000),48000,p,dest)
            p.write_text("in1,in2,in3,in4,in5,in6\n0,0,0,0,0,2\n")
            bad=root/"bad"
            with self.assertRaises(ValueError):run(12,(470,5600,100000),48000,p,bad)
            self.assertFalse(bad.exists())
