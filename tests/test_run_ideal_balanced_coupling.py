"""Exact native runner, browser fixture parity and no-overwrite refusals."""
import subprocess
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from scripts.run_ideal_balanced_coupling import ROOT, run, DIFF_LOADS

NODE = """
require('./web/ideal-balanced-coupling-kernels.js');
require('./web/ideal-balanced-coupling-runtime.js');
const io=require('./web/ideal-balanced-coupling-csv.js');
process.stdout.write(process.argv[1]==='fixture'?io.fixture():io.run(io.fixture(),Number(process.argv[1]),48000).csv);
"""
class RunIdealBalancedCouplingTest(TestCase):
    def test_actual_native_and_static_csv_parity(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);inp=p/"input.csv"
            inp.write_bytes(subprocess.check_output(["node","-e",NODE,"fixture"],cwd=ROOT,timeout=30))
            for load in DIFF_LOADS:
                out=p/f"{int(load)}.csv"
                receipt=run(inp,out,48000,int(load))
                self.assertEqual(receipt["frames"],19200)
                self.assertFalse(receipt["whole_circuit_DSP_qualified"])
                expected=subprocess.check_output(["node","-e",NODE,str(int(load))],cwd=ROOT,timeout=30)
                a,b=out.read_text().splitlines(), expected.decode().splitlines()
                self.assertEqual(a[0],b[0]);self.assertEqual(a[0],"positive_V,negative_V")
                self.assertEqual(len(a),len(b))
                worst=0
                for ar,br in zip(a[1:],b[1:]):
                    ap,an=map(float,ar.split(","));bp,bn=map(float,br.split(","))
                    self.assertEqual(ap,-an);self.assertEqual(bp,-bn)
                    worst=max(worst,abs(ap-bp),abs(an-bn))
                self.assertLess(worst,2e-6)
                print(f"load={load:g} native/static 38400 scalars worst_V={worst:.9g}")

    def test_refusal_before_compile_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);inp=p/"input.csv";out=p/"output.csv"
            invalid=[b"in1\n.01\n",b"in1\n0\n.11\n",b"in1\n0\nNaN\n",b"in1,in2\n0,0\n"]
            with patch("scripts.run_ideal_balanced_coupling.run_frames") as compile:
                for raw in invalid:
                    inp.write_bytes(raw)
                    with self.assertRaises(ValueError):run(inp,out,48000,600)
                inp.write_bytes(b"in1\n0\n")
                for r,l in [(44100,600),(48000,601),(48000,"600")]:
                    with self.assertRaises(ValueError):run(inp,out,r,l)
                self.assertFalse(out.exists());compile.assert_not_called()
                out.write_bytes(b"keep")
                with self.assertRaises(ValueError):run(inp,out,48000,600)
                self.assertEqual(out.read_bytes(),b"keep");compile.assert_not_called()
