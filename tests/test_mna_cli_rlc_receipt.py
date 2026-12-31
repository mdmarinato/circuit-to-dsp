"""Inductive CLI audit is explicit, fail-closed and separate from R/C."""

from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from circuit2vult.automatic import convert
from scripts import check_mna_reduction as audit

ROOT=Path(__file__).resolve().parents[1]
CLI=ROOT/"circuit2vult/circuit2vult.py"
RLC=ROOT/"examples/series_rlc_high_pass.cir"
RC=ROOT/"examples/rc_high_pass.cir"


class RlcGateTests(unittest.TestCase):
    def test_staged_flag_is_not_ignored(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/"out"
            call=subprocess.run([sys.executable,str(CLI),str(RLC),"--mna-audit-rlc",
                                 "--stage","extract","--out",str(out)],cwd=ROOT,text=True,
                                capture_output=True,timeout=30)
            self.assertNotEqual(call.returncode,0)
            self.assertIn("--mna-audit-rlc requires automatic conversion",call.stderr)
            self.assertFalse(out.exists())

    def test_profiles_are_mutually_exclusive_and_retain_their_scopes(self):
        with TemporaryDirectory() as tmp, patch("circuit2vult.automatic.compare_filter") as check:
            out=Path(tmp)/"out"
            for path,kw in ((RLC,{"mna_audit":True}),
                            (RC,{"mna_audit_rlc":True}),
                            (RLC,{"mna_audit":True,"mna_audit_rlc":True}),
                            (RLC,{"mna_audit_rlc":True,"wdf":True})):
                with self.subTest(path=path,kw=kw), self.assertRaises(ValueError):
                    convert(path,out,**kw)
            check.assert_not_called()
            self.assertFalse(out.exists())

    def test_existing_product_gate_and_audit_blocker_leave_no_bundle(self):
        with TemporaryDirectory() as tmp, patch("circuit2vult.automatic.compare_filter",
                return_value=SimpleNamespace(passou=False,teste="test",detalhes={})), \
                patch.object(audit,"compare_checked_product") as experimental:
            out=Path(tmp)/"out"
            report=convert(RLC,out,mna_audit_rlc=True)
            self.assertEqual(report["status"],"failed")
            experimental.assert_not_called()
            self.assertFalse(out.exists())
        with TemporaryDirectory() as tmp, patch("circuit2vult.automatic.compare_filter",
                return_value=SimpleNamespace(passou=True,teste="test",detalhes={})), \
                patch.object(audit,"compare_checked_product",side_effect=ValueError("test blocker")):
            out=Path(tmp)/"out";out.mkdir()
            report=convert(RLC,out,mna_audit_rlc=True)
            self.assertEqual(report["status"],"unverified")
            self.assertEqual(report["mna_audit"]["profile"],"rlc")
            self.assertEqual(report["mna_audit"]["status"],"blocked")
            self.assertEqual(list(out.iterdir()),[])


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node"),
                     "Pinned Vult and Node required.")
class RlcReceiptTests(unittest.TestCase):
    def test_real_cli_inductor_receipt_and_original_source_bytes(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/"audited"
            call=subprocess.run([sys.executable,str(CLI),str(RLC),"--mna-audit-rlc",
                                 "--out",str(out)],cwd=ROOT,text=True,capture_output=True,timeout=60)
            self.assertEqual(call.returncode,0,call.stdout+call.stderr)
            self.assertEqual(json.loads(call.stdout)["mna_audit_profile"],"rlc")
            report=json.loads((out/"report.json").read_text())
            receipt=report["mna_audit"]
            self.assertEqual(receipt["profile"],"rlc")
            self.assertEqual(receipt["input_sha256"],sha256(RLC.read_bytes()).hexdigest())
            self.assertEqual(receipt["product_source_sha256"],sha256((out/"Circuit.vult").read_bytes()).hexdigest())
            current=receipt["probes"]["inductor:l1"]
            self.assertTrue(current["passed"])
            self.assertIn("peak_abs_error_a_per_v",current)
            self.assertEqual(report["hardware"],"not_run")
            ordinary=Path(tmp)/"ordinary"
            self.assertEqual(convert(RLC,ordinary)["status"],"passed")
            self.assertEqual((ordinary/"Circuit.vult").read_bytes(),(out/"Circuit.vult").read_bytes())
            self.assertEqual((ordinary/"circuit.cir").read_bytes(),(out/"circuit.cir").read_bytes())

    def test_current_only_mutation_stops_actual_publication(self):
        original=audit.reduce_independent_storage
        def mutant(model,name,*,probe="node"):
            k=original(model,name,probe=probe)
            return replace(k,observe=(0.,0.),direct=0.) if probe=="inductor" else k
        with TemporaryDirectory() as tmp,patch.object(audit,"reduce_independent_storage",side_effect=mutant):
            out=Path(tmp)/"out"
            report=convert(RLC,out,mna_audit_rlc=True)
            self.assertEqual(report["status"],"failed")
            self.assertTrue(report["mna_audit"]["product"]["passed"])
            self.assertFalse(report["mna_audit"]["probes"]["inductor:l1"]["passed"])
            self.assertFalse(out.exists())

    def test_current_failure_preserves_known_good_bytes_if_destination_fills(self):
        original_reduce=audit.reduce_independent_storage
        original_audit=audit.compare_checked_product
        def mutant(model,name,*,probe="node"):
            kernel=original_reduce(model,name,probe=probe)
            return replace(kernel,observe=(0.,0.),direct=0.) if probe=="inductor" else kernel
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            known=folder/"known"
            self.assertEqual(convert(RLC,known)["status"],"passed")
            expected={p.name:p.read_bytes() for p in known.iterdir()}
            out=folder/"out";out.mkdir()
            def competing_bundle(data,graph,product,*,rlc=False):
                # Simulate a concurrent writer filling the initially empty
                # destination with a previously checked bundle.
                receipt=original_audit(data,graph,product,rlc=rlc)
                for name,content in expected.items():
                    (out/name).write_bytes(content)
                return receipt
            with patch.object(audit,"reduce_independent_storage",side_effect=mutant), \
                    patch.object(audit,"compare_checked_product",side_effect=competing_bundle):
                report=convert(RLC,out,mna_audit_rlc=True)
            self.assertEqual(report["status"],"failed")
            self.assertTrue(report["mna_audit"]["product"]["passed"])
            self.assertFalse(report["mna_audit"]["probes"]["inductor:l1"]["passed"])
            self.assertEqual({p.name:p.read_bytes() for p in out.iterdir()},expected)
            with patch.object(audit,"compare_checked_product") as check, self.assertRaises(ValueError):
                convert(RLC,out,mna_audit_rlc=True)
            check.assert_not_called()
            self.assertEqual({p.name:p.read_bytes() for p in out.iterdir()},expected)
