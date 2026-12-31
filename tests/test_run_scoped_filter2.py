"""Synthetic small-signal actual fixed Filter2 runner; no startup certification."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import numpy as np

from scripts.run_scoped_filter2 import run, select
from scripts.check_scoped_filter2_portability import witness_bank


class RunScopedFilter2Tests(TestCase):
    def test_both_exact_Q_profiles_and_independent_lane(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "input.csv"
            path.write_bytes(b"in1,in2\n.03,0\n" + b"0,0\n"*511)
            for i, q in enumerate((.2, .8)):
                out = root / str(i)
                report = run(q, 48000, path, out)
                self.assertEqual(report, json.loads((out/"report.json").read_text()))
                self.assertEqual(report["input_sha256"], sha256(path.read_bytes()).hexdigest())
                self.assertEqual(report["output_sha256"], sha256((out/"output.csv").read_bytes()).hexdigest())
                y = np.loadtxt(out/"output.csv", delimiter=",", skiprows=1)
                self.assertEqual(y.shape, (512,2))
                self.assertTrue(np.any(y[:,0] != 0))
                self.assertTrue(np.all(y[:,1] == 0))
                self.assertEqual(report["compiler_qualification"]["trace_witness"], witness_bank()[q]["trace_witness"])
                self.assertFalse(report["short_settle_qualified"])
                self.assertFalse(report["transient_qualified"])
                self.assertEqual(report["physical_fidelity"], "not_run")

    def test_no_unobserved_controls_or_implicit_rate(self):
        for q in (0, .5, True, "0.2"):
            with self.assertRaises(ValueError):
                select(q)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = root/"in.csv"
            p.write_bytes(b"in1,in2\n0,0\n")
            with self.assertRaises(ValueError):
                run(.2, 44100, p, root/"out")
            self.assertFalse((root/"out").exists())
