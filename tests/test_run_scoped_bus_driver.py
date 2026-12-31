from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import json
import numpy as np
from scripts.run_scoped_bus_driver import run
from scripts.build_scoped_bus_driver_sources import OUT_PROBES
class RunScopedBusDriverTests(TestCase):
    def test_actual_named_six_observations_open_and_closed_fixed_bus(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/"input.csv";data=b"in1,in2\n.05,.025\n"+b"0,0\n"*255;p.write_bytes(data)
            for closed in (False,True):
                dest=root/str(closed);m=run(12,(True,True),closed,1000,48000,p,dest)
                self.assertEqual(m,json.loads((dest/"report.json").read_text()))
                self.assertEqual(m["input_sha256"],sha256(data).hexdigest())
                result=(dest/"output.csv").read_bytes()
                self.assertEqual(m["output_sha256"],sha256(result).hexdigest())
                self.assertEqual(result.splitlines()[0].decode(),",".join(OUT_PROBES))
                y=np.loadtxt(dest/"output.csv",delimiter=",",skiprows=1)
                self.assertEqual(y.shape,(256,6));self.assertTrue(np.all(np.max(abs(y[:,:4]),axis=0)>0))
                if closed:
                    self.assertTrue(np.array_equal(y[:,4],y[:,1]));self.assertTrue(np.array_equal(y[:,5],y[:,3]))
                else:self.assertTrue(np.all(y[:,4:]==0))
                self.assertEqual(m["latency_samples"],64);self.assertFalse(m["actual_power_qualified"])
            p.write_text("in1,in2\n.11,0\n")
            with self.assertRaises(ValueError):run(12,(True,True),False,1000,48000,p,root/"bad")
            self.assertFalse((root/"bad").exists())
