"""Actual signed bundle integrity checks reject local tampering, not authentication."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from circuit2vult.automatic import convert
from scripts.verify_sallen_signed_receipt import verify
from scripts import check_sallen_signed_export as gate

ROOT=Path(__file__).resolve().parents[1]
INPUT=ROOT/"examples/sallen_key.cir"


@unittest.skipUnless(os.name=="posix" and hasattr(os,"O_NOFOLLOW")
                     and (ROOT/"node_modules/.bin/vultc").is_file()
                     and shutil.which("node") and shutil.which("c++"),
                     "POSIX, pinned Vult, Node and C++ required.")
class ReceiptIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp=TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.pristine=Path(temp.name)/"bundle"
        report=convert(INPUT,cls.pristine,signed_sallen_key=True)
        if report["status"]!="passed":
            raise AssertionError(report)

    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name)
        self.bundle=self.folder/"bundle"
        shutil.copytree(self.pristine,self.bundle)

    def mutate(self,change):
        path=self.bundle/"report.json"
        report=json.loads(path.read_text())
        change(report)
        path.write_text(json.dumps(report,allow_nan=False))

    def test_actual_bundle_verifies_without_remeasurement_or_authenticity_claim(self):
        with patch.object(gate,"qualify_candidate") as candidate:
            result=verify(self.bundle,INPUT)
            candidate.assert_not_called()
        self.assertEqual(result["integrity"],"verified")
        self.assertEqual(result["authenticity"],"not_verified")
        self.assertEqual(result["remeasurement"],"not_run")
        cli=subprocess.run([sys.executable,"-m","scripts.verify_sallen_signed_receipt",
                            str(self.bundle),"--input",str(INPUT)],cwd=ROOT,
                           capture_output=True,text=True,timeout=10)
        self.assertEqual(cli.returncode,0,cli.stdout+cli.stderr)
        self.assertEqual(json.loads(cli.stdout),result)

    def test_opt_in_remeasurement_compiles_only_graph_derived_source(self):
        result=verify(self.bundle,INPUT,remeasure=True)
        self.assertEqual(result["remeasurement"],"passed")
        self.assertEqual(result["authenticity"],"not_verified")
        self.assertEqual(result["hardware"],"not_run")
        path=self.bundle/"Circuit.vult";path.write_text("not generated source")
        with patch("scripts.verify_sallen_signed_receipt.compare_filter") as compare:
            with self.assertRaisesRegex(ValueError,"Candidate source differs"):
                verify(self.bundle,INPUT,remeasure=True)
            compare.assert_not_called()

    def test_mismatched_input_is_rejected(self):
        changed=self.folder/"changed.cir"
        changed.write_bytes(INPUT.read_bytes().replace(b"20n",b"21n"))
        with self.assertRaisesRegex(ValueError,"input SHA-256"):
            verify(self.bundle,changed)

    def test_source_or_circuit_tampering_is_rejected(self):
        source=self.bundle/"Circuit.vult"
        original=source.read_bytes()
        source.write_bytes(original+b"// altered\n")
        with self.assertRaisesRegex(ValueError,"Candidate source differs"):
            verify(self.bundle,INPUT)
        source.write_bytes(original)
        deck=self.bundle/"circuit.cir"
        deck.write_bytes(deck.read_bytes().replace(b"20n",b"21n"))
        with self.assertRaisesRegex(ValueError,"Normalized circuit"):
            verify(self.bundle,INPUT)

    def test_candidate_metric_mutation_and_stimulus_mutation(self):
        for key,value in (("candidate_native_vs_js_v",1.1e-7),("candidate_js_vs_reference_v",1.1e-10),
                          ("reference_precision_convergence_v",1e-13)):
            with self.subTest(key=key):
                shutil.copyfile(self.pristine/"report.json",self.bundle/"report.json")
                self.mutate(lambda r:r["sallen_precision"]["comparison"]["metrics"].__setitem__(key,value))
                with self.assertRaisesRegex(ValueError,"metrics missing or outside"):
                    verify(self.bundle,INPUT)
        shutil.copyfile(self.pristine/"report.json",self.bundle/"report.json")
        self.mutate(lambda r:r["sallen_precision"]["comparison"].__setitem__("stimulus_sha256","0"*64))
        with self.assertRaisesRegex(ValueError,"stimulus identity"):
            verify(self.bundle,INPUT)

    def test_ac_point_grid_and_aggregate_tampering_are_rejected(self):
        for key,value,reason in (("hz",21.,"frequency grid"),
                                 ("gain_error_db",1.,"point error exceeds"),
                                 ("phase_error_deg",.005,"aggregate errors disagree")):
            with self.subTest(key=key):
                shutil.copyfile(self.pristine/"report.json",self.bundle/"report.json")
                def mutate(r):
                    r["measurement"]["points"][0][key]=value
                    r["sallen_precision"]["comparison"]["candidate_measurement"]["points"][0][key]=value
                self.mutate(mutate)
                with self.assertRaisesRegex(ValueError,reason):
                    verify(self.bundle,INPUT)

    def test_native_wrapper_and_nested_comparison_mismatch_are_rejected(self):
        self.mutate(lambda r:r["sallen_precision"]["comparison"]["candidate_wrapper"]
                    .__setitem__("generated_cpp_sha256","0"*64))
        with self.assertRaisesRegex(ValueError,"wrapper receipt"):
            verify(self.bundle,INPUT)
        shutil.copyfile(self.pristine/"report.json",self.bundle/"report.json")
        self.mutate(lambda r:r["sallen_precision"]["comparison"]["candidate_measurement"]
                    .__setitem__("kernel_sha256","0"*64))
        with self.assertRaisesRegex(ValueError,"nested AC receipts differ"):
            verify(self.bundle,INPUT)

    def test_duplicate_json_and_nonfinite_numeric_evidence_are_rejected(self):
        path=self.bundle/"report.json"
        path.write_text('{"status":"passed","status":"passed"}')
        with self.assertRaisesRegex(ValueError,"Duplicate JSON key"):
            verify(self.bundle,INPUT)
        report=json.loads((self.pristine/"report.json").read_text())
        report["sallen_precision"]["comparison"]["metrics"]["candidate_native_vs_js_v"]=float("nan")
        path.write_text(json.dumps(report))
        with self.assertRaisesRegex(ValueError,"Invalid JSON constant"):
            verify(self.bundle,INPUT)

    def test_extra_member_and_symlink_are_rejected_without_following(self):
        extra=self.bundle/"extra.txt";extra.write_text("unexpected")
        with self.assertRaisesRegex(ValueError,"extra entries"):
            verify(self.bundle,INPUT)
        extra.unlink()
        source=self.bundle/"Circuit.vult";source.unlink()
        source.symlink_to(self.pristine/"Circuit.vult")
        with self.assertRaises(OSError):
            verify(self.bundle,INPUT)
        source.unlink()
        shutil.copyfile(self.pristine/"Circuit.vult",source)
        alias=self.folder/"alias";alias.symlink_to(self.bundle,target_is_directory=True)
        with self.assertRaises(OSError):
            verify(alias,INPUT)
