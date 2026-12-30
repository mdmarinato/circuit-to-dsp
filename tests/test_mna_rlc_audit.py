"""Explicit standalone mixed-state audit, including direct ngspice currents."""

from dataclasses import replace
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from scripts import check_mna_reduction as audit
from scripts.spice_decks import ac_responses

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
CASES = ("loaded_rl", "series_rlc", "series_rlc_band_pass",
         "series_rlc_high_pass", "parallel_resonator")


class RlcScopeTests(unittest.TestCase):
    def test_rc_default_and_inductive_mode_have_separate_scope(self):
        with patch.object(audit, "convert") as convert:
            with self.assertRaisesRegex(ValueError, "bounded R/C"):
                audit.run((EXAMPLES/"series_rlc.cir").read_bytes())
            with self.assertRaisesRegex(ValueError, "at least one inductor"):
                audit.run_rlc((EXAMPLES/"rc_low_pass.cir").read_bytes())
            with self.assertRaises(ValueError):
                audit.run_rlc(b"R1 in a 100\nL1 a out 10m\nC1 out 0 10n\nC2 a 0 10n\n")
            convert.assert_not_called()

    def test_current_probe_is_direct_and_preserves_orientation(self):
        # Explicit physical orientation; swapping L terminals reverses
        # current while node voltages are identical in native ngspice.
        original = ".netlist\nR1 in a 47\nL1 a out 10m\nR2 out 0 100\n.end\n"
        reversed_deck = original.replace("L1 a out", "L1 out a")
        f = np.array([20.,1000.,20000.])
        ref = ac_responses({"original": original, "reverse": reversed_deck},f,
                           probes=("out",),current_probes=("l1",))
        first,second=np.array(ref["original"]),np.array(ref["reverse"])
        expected=1/(147+2j*np.pi*f*.01)
        np.testing.assert_allclose(first[:,1],expected,rtol=1e-7,atol=2e-10)
        np.testing.assert_allclose(first[:,0],second[:,0],rtol=1e-7,atol=2e-8)
        np.testing.assert_allclose(first[:,1],-second[:,1],rtol=1e-7,atol=2e-10)
        with self.assertRaises(ValueError):
            ac_responses({"invalid":original},f,probes=("out",),current_probes=("l1;quit",))


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node"),
                     "Pinned Vult and Node required.")
class RlcNumericAuditTests(unittest.TestCase):
    def test_all_five_examples_have_oriented_current_receipts(self):
        for name in CASES:
            with self.subTest(name=name):
                report = audit.run_rlc((EXAMPLES/(name+".cir")).read_bytes())
                self.assertEqual(report["status"], "passed")
                current=report["probes"]["inductor:l1"]
                self.assertIn("peak_abs_error_a_per_v", current)
                self.assertNotIn("peak_abs_error_v_per_v", current)
                self.assertTrue(current["passed"])
                self.assertNotEqual(current["positive"],current["negative"])
                self.assertEqual(report["limits"]["absolute_a_per_v"], 2e-10)

    def test_current_only_mutation_cannot_be_hidden_by_correct_output(self):
        original=audit.reduce_independent_storage
        def zero_current(model, name, *, probe="node"):
            kernel=original(model,name,probe=probe)
            if probe == "inductor":
                return replace(kernel, observe=(0.,0.), direct=0.)
            return kernel
        with patch.object(audit,"reduce_independent_storage",side_effect=zero_current):
            report=audit.run_rlc((EXAMPLES/"series_rlc.cir").read_bytes())
        self.assertEqual(report["status"],"failed")
        self.assertTrue(report["product"]["passed"])
        self.assertTrue(report["probes"]["node:out"]["passed"])
        self.assertFalse(report["probes"]["inductor:l1"]["passed"])

    def test_explicit_command_does_not_write_artifacts(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"owned.cir"
            data=(EXAMPLES/"loaded_rl.cir").read_bytes()
            path.write_bytes(data)
            result=subprocess.run([sys.executable,"-m","scripts.check_mna_reduction","--rlc",str(path)],
                                  cwd=ROOT,capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"],"passed")
            self.assertEqual(list(Path(tmp).iterdir()),[path])
            self.assertEqual(path.read_bytes(),data)
