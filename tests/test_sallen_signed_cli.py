"""Explicit signed Sallen-Key correction cannot bypass original or native gates."""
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
from circuit2dsp.kicad_spice import read_uploaded_netlist
from scripts import check_sallen_signed_export as gate
from scripts.check_mna_sallen_key import STRATA,SLOW,deck
from scripts.check_sallen_product_migration import NOVEL
from scripts.check_sallen_signed_migration import HOLDOUT

ROOT=Path(__file__).resolve().parents[1]
CLI=ROOT/"circuit2vult/circuit2vult.py"
EXAMPLES=ROOT/"examples"
SALLEN=EXAMPLES/"sallen_key.cir"


class SignedScopeTests(unittest.TestCase):
    def test_exact_labeled_reference_and_alternative_ids(self):
        data=deck(STRATA[2],reverse=True).replace(b"R1 ",b"R7 ").replace(b"R2 ",b"R12 ")
        graph=read_uploaded_netlist(data)
        case=gate.signed_scope(data,graph)
        self.assertEqual(case.literals,STRATA[2].literals)
        self.assertEqual(str(case.r1),"47000")
        self.assertEqual(str(case.c1),"1E-7")
        with self.assertRaisesRegex(ValueError,"graph differs"):
            gate.signed_scope(deck(STRATA[0]),graph)

    def test_exclusive_scope_rejects_before_measurement(self):
        with TemporaryDirectory() as tmp,patch("circuit2vult.automatic.compare_filter") as compare:
            path,out=Path(tmp)/"wrong.cir",Path(tmp)/"out"
            path.write_bytes(deck(STRATA[0],broken=True))
            for source,kwargs in ((EXAMPLES/"series_rlc.cir",{}),(path,{}),
                                  (SALLEN,{"wdf":True}),(SALLEN,{"mna_audit_rlc":True}),
                                  (SALLEN,{"opamp":object()}),
                                  (EXAMPLES/"parallel_resonator.cir",{})):
                with self.subTest(source=source,kwargs=kwargs),self.assertRaises(ValueError):
                    convert(source,out,signed_sallen_key=True,**kwargs)
            fake_pdf=Path(tmp)/"wrong.pdf"
            fake_pdf.write_bytes(deck(STRATA[0]))
            with patch("circuit2vult.automatic.read_graph") as read:
                with self.assertRaisesRegex(ValueError,"plain text netlists"):
                    convert(fake_pdf,out,signed_sallen_key=True)
                read.assert_not_called()
            huge=Path(tmp)/"huge.cir"
            huge.write_bytes(b" "*65537)
            with self.assertRaisesRegex(ValueError,"64 KiB"):
                convert(huge,out,signed_sallen_key=True)
            compare.assert_not_called()
            self.assertFalse(out.exists())

    def test_stage_option_cannot_ignore_signed_precision(self):
        result=subprocess.run([sys.executable,str(CLI),str(SALLEN),"--signed-sallen-key","--stage","vultgen"],
                              cwd=ROOT,capture_output=True,text=True,timeout=15)
        self.assertNotEqual(result.returncode,0)
        self.assertIn("--signed-sallen-key requires automatic conversion",result.stderr)

    def test_original_failure_skips_correction_and_preserves_destination(self):
        with TemporaryDirectory() as tmp,patch("circuit2vult.automatic.compare_filter",
                       return_value=SimpleNamespace(passou=False,teste="ac",detalhes={})), \
                patch.object(gate,"signed_candidate") as candidate:
            out=Path(tmp)/"out";out.mkdir()
            ino=out.stat().st_ino
            report=convert(SALLEN,out,signed_sallen_key=True)
            self.assertEqual(report["status"],"failed")
            candidate.assert_not_called()
            self.assertEqual(out.stat().st_ino,ino)
            self.assertFalse(list(out.iterdir()))

    def test_candidate_refusal_and_receipt_mutation_fail_closed(self):
        good=SimpleNamespace(passou=True,teste="ac",detalhes={})
        for evidence,expected in (({"candidate_passed":False},"failed"),
                                  ({"candidate_passed":True},"unverified"),
                                  ({},"unverified"),({"candidate_passed":"true"},"unverified")):
            with self.subTest(evidence=evidence),TemporaryDirectory() as tmp, \
                    patch("circuit2vult.automatic.compare_filter",return_value=good), \
                    patch.object(gate,"signed_candidate",return_value=("candidate",evidence)):
                out=Path(tmp)/"out";out.mkdir()
                report=convert(SALLEN,out,signed_sallen_key=True)
                self.assertEqual(report["status"],expected)
                self.assertFalse(list(out.iterdir()))

    def test_concurrent_destination_writer_is_preserved_even_after_candidate_pass(self):
        from circuit2dsp.circuit_graph import to_netlist
        good=SimpleNamespace(passou=True,teste="ac",detalhes={})
        with TemporaryDirectory() as tmp,patch("circuit2vult.automatic.compare_filter",return_value=good):
            out=Path(tmp)/"out";out.mkdir()
            def race(data,graph,old,measurement):
                (out/"new.txt").write_text("concurrent content")
                source="candidate"
                h=sha256(source.encode()).hexdigest()
                return source,{"candidate_passed":True,"input_sha256":sha256(data).hexdigest(),
                               "original_source_sha256":sha256(old.encode()).hexdigest(),
                               "candidate_source_sha256":h,
                               "candidate_measurement":{"source_sha256":h,
                                   "netlist_sha256":sha256(to_netlist(graph).encode()).hexdigest()}}
            with patch.object(gate,"signed_candidate",side_effect=race):
                with self.assertRaisesRegex(ValueError,"new or empty output directory"):
                    convert(SALLEN,out,signed_sallen_key=True)
            self.assertEqual((out/"new.txt").read_text(),"concurrent content")
            self.assertEqual(list(out.iterdir()),[out/"new.txt"])

    def test_invalid_measurement_identity_never_reaches_candidate(self):
        data=SALLEN.read_bytes()
        graph=read_uploaded_netlist(data)
        from circuit2dsp.second_order import second_order_model
        old=second_order_model(graph)[2]
        with patch.object(gate,"qualify_candidate") as qualify:
            with self.assertRaisesRegex(ValueError,"identity or limits"):
                gate.signed_candidate(data,graph,old,{})
            qualify.assert_not_called()


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file()
                     and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class SignedCLIRealTests(unittest.TestCase):
    def test_real_low_and_high_correction_receipts_and_ordinary_default(self):
        for case in (STRATA[2],NOVEL[8]):
            with self.subTest(case=case.name),TemporaryDirectory() as tmp:
                folder=Path(tmp);path=folder/"owned.cir";out=folder/"signed";ordinary=folder/"ordinary"
                data=deck(case,reverse=True);path.write_bytes(data)
                process=subprocess.run([sys.executable,str(CLI),str(path),"--signed-sallen-key","--out",str(out)],
                                       cwd=ROOT,capture_output=True,text=True,timeout=120)
                self.assertEqual(process.returncode,0,process.stdout+process.stderr)
                report=json.loads((out/"report.json").read_text())
                evidence=report["sallen_precision"]["comparison"]
                self.assertTrue(evidence["candidate_passed"])
                self.assertEqual(evidence["input_sha256"],sha256(data).hexdigest())
                output=(out/"Circuit.vult").read_bytes()
                self.assertEqual(evidence["candidate_source_sha256"],sha256(output).hexdigest())
                self.assertEqual(report["measurement"]["source_sha256"],sha256(output).hexdigest())
                self.assertLessEqual(evidence["metrics"]["candidate_native_vs_js_v"],1e-7)
                self.assertTrue(evidence["candidate_wrapper"]["wrapper_passed"])
                self.assertNotIn("mna_audit",report)
                default=convert(path,ordinary)
                self.assertEqual(default["status"],"passed")
                self.assertNotIn("sallen_precision",default)
                self.assertEqual(evidence["original_source_sha256"],
                                 sha256((ordinary/"Circuit.vult").read_bytes()).hexdigest())
                self.assertNotEqual(output,(ordinary/"Circuit.vult").read_bytes())

    def test_known_held_out_failure_and_near_static_never_publish(self):
        for case in (HOLDOUT[2],SLOW):
            with self.subTest(case=case.name),TemporaryDirectory() as tmp:
                folder=Path(tmp);path=folder/"owned.cir";out=folder/"signed"
                path.write_bytes(deck(case))
                process=subprocess.run([sys.executable,str(CLI),str(path),"--signed-sallen-key","--out",str(out)],
                                       cwd=ROOT,capture_output=True,text=True,timeout=120)
                self.assertNotEqual(process.returncode,0,process.stdout+process.stderr)
                self.assertFalse(out.exists())
                report=json.loads(process.stdout)
                if case==HOLDOUT[2]:
                    self.assertEqual(report["sallen_precision"]["status"],"failed")
                    self.assertGreater(report["sallen_precision"]["comparison"]["metrics"]["candidate_native_vs_js_v"],1e-7)
                else:
                    self.assertIn("measurable tail",report["reason"])
