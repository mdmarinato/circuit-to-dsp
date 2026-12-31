"""Real native runner and no partial/overwritten outputs."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from scripts.run_ideal_loaded_blend import run,read_input

class IdealLoadedBlendRunnerTest(TestCase):
    def test_actual_native_and_no_overwrite(self):
        with TemporaryDirectory()as tmp:
            p=Path(tmp);source=p/"in.csv";out=p/"out.csv"
            source.write_text("in1,in2,in3,in4\n.05,0,0,0\n0,0,.05,0\n")
            result=run(source,out,48000,[1,1])
            self.assertEqual(result["frames"],2);self.assertFalse(result["whole_circuit_DSP_qualified"])
            raw=out.read_bytes();rows=raw.decode().splitlines()
            self.assertEqual(rows[0],"out1,out2")
            a,b=[list(map(float,line.split(",")))for line in rows[1:]]
            self.assertEqual((a[1],b[0]),(0,0))
            self.assertAlmostEqual(a[0],.05*2.2/3*100/101,places=6)
            self.assertAlmostEqual(b[1],a[0],places=8)
            with self.assertRaises(ValueError):run(source,out,48000,[1,1])
            self.assertEqual(out.read_bytes(),raw)
    def test_refuse_before_compile_and_no_partial_file(self):
        with TemporaryDirectory()as tmp:
            p=Path(tmp);source=p/"in.csv";out=p/"out.csv"
            for text,rate,controls in (("in1,in2,in3,in4\n.11,0,0,0\n",48000,[.5,.5]),
                 ("in1,in2,in3,in4\n.1,0,0,0\n",44100,[.5,.5]),
                 ("in1,in2,in3,in4\n.1,0,0,0\n",48000,[1.1,.5])):
                source.write_text(text)
                with patch("scripts.run_ideal_loaded_blend.run_frames")as compile:
                    with self.assertRaises(ValueError):run(source,out,rate,controls)
                    compile.assert_not_called()
                self.assertFalse(out.exists())
