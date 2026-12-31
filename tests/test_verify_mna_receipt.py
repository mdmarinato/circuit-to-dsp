"""MNA bundle artifact/probe/complex-point consistency and optional remeasurement."""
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
from scripts import check_mna_reduction as audit
from scripts.verify_mna_receipt import verify

ROOT=Path(__file__).resolve().parents[1]
DECKS={"rc":ROOT/"examples/bridge_rc.cir",
       "rlc":ROOT/"examples/series_rlc_high_pass.cir",
       "rlc-kernel":ROOT/"examples/series_rlc_high_pass.cir"}
OPTIONS={"rc":{"mna_audit":True},"rlc":{"mna_audit_rlc":True},"rlc-kernel":{"mna_kernel_rlc":True}}


@unittest.skipUnless(os.name=="posix" and hasattr(os,"O_NOFOLLOW")
                     and (ROOT/"node_modules/.bin/vultc").is_file()
                     and shutil.which("node") and shutil.which("c++"),
                     "POSIX, pinned Vult, Node and C++ required")
class VerifyMNA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=TemporaryDirectory();cls.addClassCleanup(tmp.cleanup);cls.root=Path(tmp.name)
        for name,path in DECKS.items():
            r=convert(path,cls.root/name,**OPTIONS[name])
            if r["status"]!="passed":raise AssertionError(r)

    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup);self.folder=Path(tmp.name)

    def copy(self,name):
        out=self.folder/name
        if out.exists():shutil.rmtree(out)
        shutil.copytree(self.root/name,out)
        return out

    def mutate(self,out,fn):
        p=out/"report.json";r=json.loads(p.read_text());fn(r);p.write_text(json.dumps(r))

    def test_real_three_profile_integrity_and_explicit_profile(self):
        for profile in DECKS:
            with self.subTest(profile=profile),patch.object(audit,"compare_checked_product") as measure:
                r=verify(self.root/profile,DECKS[profile],profile=profile)
                self.assertEqual(r["integrity"],"verified")
                self.assertEqual(r["authenticity"],"not_verified")
                self.assertEqual(r["remeasurement"],"not_run")
                measure.assert_not_called()
        with self.assertRaises(ValueError):
            verify(self.root/"rlc-kernel",DECKS["rlc-kernel"],profile="rlc")
        cli=subprocess.run([sys.executable,"-m","scripts.verify_mna_receipt",str(self.root/"rc"),
                           "--input",str(DECKS["rc"]),"--profile","rc"],cwd=ROOT,capture_output=True,text=True,timeout=20)
        self.assertEqual(cli.returncode,0,cli.stderr)

    def test_remeasurement_runs_only_graph_derived_source(self):
        out=self.copy("rlc-kernel")
        self.assertEqual(verify(out,DECKS["rlc-kernel"],profile="rlc-kernel",remeasure=True)["remeasurement"],"passed")
        (out/"Circuit.vult").write_text("invalid")
        with patch.object(audit,"compare_checked_product") as gate:
            with self.assertRaisesRegex(ValueError,"graph-derived"):
                verify(out,DECKS["rlc-kernel"],profile="rlc-kernel",remeasure=True)
            gate.assert_not_called()

    def test_point_and_unit_and_population_mutations(self):
        for fn in (
            lambda r:r["mna_audit"]["probes"]["inductor:l1"]["frequency_points"]["js_re_im"][0].__setitem__(0,1.),
            lambda r:r["mna_audit"]["probes"]["inductor:l1"]["frequency_points"].__setitem__("unit","V/V"),
            lambda r:r["mna_audit"]["probes"].pop("inductor:l1"),
            lambda r:r["mna_audit"]["probes"]["inductor:l1"].__setitem__("positive","0"),
            lambda r:r["mna_audit"]["mapped_hz"].__setitem__(0,21.),
            lambda r:r["mna_audit"]["product"]["frequency_points"].pop("reference_re_im"),
        ):
            out=self.copy("rlc");self.mutate(out,fn)
            with self.assertRaises(ValueError):verify(out,DECKS["rlc"],profile="rlc")

    def test_native_nonimpulse_and_balance_mutations(self):
        for fn in (
            lambda r:r["mna_kernel"]["comparison"]["state_balance"].__setitem__("current_scale_ohms",17.),
            lambda r:r["mna_kernel"]["comparison"]["nonimpulse"].__setitem__("native_vs_js_peak_v",1e-6),
            lambda r:r["mna_kernel"]["comparison"]["nonimpulse"]["native_identity"].__setitem__("generated_cpp_sha256","0"*64),
            lambda r:r["mna_audit"]["product"]["native_float32"].__setitem__("waveform_delta_v",1e-6),
            lambda r:r["mna_audit"]["product"].__setitem__("compiled_js_sha256","0"*64),
        ):
            out=self.copy("rlc-kernel");self.mutate(out,fn)
            with self.assertRaises(ValueError):verify(out,DECKS["rlc-kernel"],profile="rlc-kernel")

    def test_nonimpulse_identity_tampering_blocks_actual_candidate_publication(self):
        path=DECKS["rlc-kernel"]
        real=audit.series_rlc_candidate
        def altered(*args,**kwargs):
            source,proof=real(*args,**kwargs)
            proof["nonimpulse"]["native_identity"]["generated_cpp_sha256"]="0"*64
            return source,proof
        out=self.folder/"blocked"
        with patch.object(audit,"series_rlc_candidate",side_effect=altered):
            report=convert(path,out,mna_kernel_rlc=True)
        self.assertEqual(report["status"],"unverified",report)
        self.assertEqual(report["mna_kernel"]["status"],"blocked")
        self.assertIn("native identities differ",report["mna_audit"]["reason"])
        self.assertFalse(out.exists())

    def test_source_input_netlist_and_symlink_mutations(self):
        out=self.copy("rc")
        with self.assertRaises(ValueError):verify(out,DECKS["rlc"],profile="rc")
        path=out/"circuit.cir";original=path.read_bytes();path.write_bytes(original+b"\n")
        with self.assertRaisesRegex(ValueError,"circuit differs"):verify(out,DECKS["rc"],profile="rc")
        path.write_bytes(original)
        source=out/"Circuit.vult";source.unlink();source.symlink_to(self.root/"rc"/"Circuit.vult")
        with self.assertRaises(OSError):verify(out,DECKS["rc"],profile="rc")

    def test_legacy_missing_point_schema_is_not_wordlessly_accepted(self):
        out=self.copy("rc")
        self.mutate(out,lambda r:r["mna_audit"].pop("frequency_points_schema"))
        with self.assertRaisesRegex(ValueError,"scope, limits or artifact identity"):
            verify(out,DECKS["rc"],profile="rc")
