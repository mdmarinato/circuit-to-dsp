"""Opt-in alternate realization cannot bypass ordinary/native publication checks."""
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

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES=ROOT/"examples"
CLI=ROOT/"circuit2vult/circuit2vult.py"
RLC=EXAMPLES/"series_rlc.cir"


class CandidateScopeTests(unittest.TestCase):
    def test_requires_series_rlc_and_exclusive_profile(self):
        with TemporaryDirectory() as tmp,patch("circuit2vult.automatic.compare_filter") as check:
            out=Path(tmp)/"out"
            for source,kw in ((EXAMPLES/"parallel_resonator.cir",{}),
                              (EXAMPLES/"loaded_rl.cir",{}),
                              (RLC,{"mna_audit_rlc":True})):
                with self.subTest(source=source,kw=kw),self.assertRaises(ValueError):
                    convert(source,out,mna_kernel_rlc=True,**kw)
            check.assert_not_called()
            self.assertFalse(out.exists())

    def test_candidate_and_native_failure_stop_publication(self):
        good=SimpleNamespace(passou=True,teste="good",detalhes={})
        bad=SimpleNamespace(passou=False,teste="bad",detalhes={})
        for fail in ("original","candidate","native"):
            with self.subTest(fail=fail),TemporaryDirectory() as tmp, \
                    patch("circuit2vult.automatic.compare_filter",side_effect=[bad] if fail=="original" else [good,bad if fail=="candidate" else good]), \
                    patch.object(audit,"series_rlc_candidate",return_value=("candidate",{"passed":True})), \
                    patch.object(audit,"compare_checked_product",return_value={"status":"failed"}) as gate:
                out=Path(tmp)/"out"
                report=convert(RLC,out,mna_kernel_rlc=True)
                self.assertEqual(report["status"],"failed")
                self.assertFalse(out.exists())
                if fail!="native":
                    gate.assert_not_called()
                else:
                    self.assertEqual(report["mna_kernel"]["status"],"failed")


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required.")
class RealCandidateTests(unittest.TestCase):
    def test_all_three_real_cli_candidates_publish_only_with_native_receipt(self):
        for name in ("series_rlc","series_rlc_band_pass","series_rlc_high_pass"):
            with self.subTest(name=name),TemporaryDirectory() as tmp:
                path=EXAMPLES/(name+".cir")
                out=Path(tmp)/"out"
                call=subprocess.run([sys.executable,str(CLI),str(path),"--mna-kernel-rlc",
                                     "--out",str(out)],cwd=ROOT,text=True,capture_output=True,timeout=90)
                self.assertEqual(call.returncode,0,call.stdout+call.stderr)
                report=json.loads((out/"report.json").read_text())
                kernel=report["mna_kernel"]
                self.assertEqual(kernel["status"],"passed")
                self.assertEqual(kernel["comparison"]["candidate_source_sha256"],
                                 sha256((out/"Circuit.vult").read_bytes()).hexdigest())
                self.assertEqual(report["mna_audit"]["product_source_sha256"],
                                 kernel["comparison"]["candidate_source_sha256"])
                self.assertTrue(report["mna_audit"]["product"]["native_float32"]["passed"])
                self.assertTrue(all(p["native_float32"]["passed"] for p in report["mna_audit"]["probes"].values()))
                ordinary=Path(tmp)/"ordinary"
                self.assertEqual(convert(path,ordinary)["status"],"passed")
                self.assertEqual(kernel["comparison"]["original_source_sha256"],
                                 sha256((ordinary/"Circuit.vult").read_bytes()).hexdigest())
                self.assertNotEqual((ordinary/"Circuit.vult").read_bytes(),(out/"Circuit.vult").read_bytes())
