import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
import numpy as np
from scripts.run_scoped_adder import run,parse_input
ROOT=Path(__file__).resolve().parents[1]


class ScopedBrowserFixtureRunnerTests(TestCase):
    def test_actual_browser_generated_fixture_through_trusted_runner(self):
        raw=subprocess.check_output(["node","-e","process.stdout.write(require('./web/scoped-adder.js').testCsv())"],cwd=ROOT)
        x=parse_input(raw,48000)
        self.assertEqual(x.shape,(9600,6))
        self.assertLessEqual(float(np.max(abs(x))),.025)
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"input.csv";p.write_bytes(raw)
            out=Path(tmp)/"output"
            report=run(12,(470,5600,100000),48000,p,out)
            y=np.loadtxt(out/"output.csv",delimiter=",",skiprows=1)
            self.assertEqual(y.shape,(9600,2))
            self.assertTrue(np.isfinite(y).all())
            self.assertEqual(report["latency_samples"],64)
            self.assertFalse(report["whole_circuit_DSP_qualified"])
            # Each independent synthetic input frequency appears in its
            # own output bus; no automatic mono fold-down.
            t=np.arange(2400,7200);f=np.array([230,680,1090,1790,2770,4310])
            w=np.exp(-2j*np.pi*np.outer(f/48000,t))/len(t)
            z=w@y[2400:7200]
            for d in range(6):
                self.assertGreater(abs(z[d,d//3]),.005)
                self.assertLess(abs(z[d,1-d//3]),1e-7)
