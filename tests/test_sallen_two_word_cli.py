"""Explicit profile selection, fail closed per input, receipt form binding."""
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
from scripts.check_mna_sallen_key import STRATA,deck
from scripts.check_sallen_signed_migration import HOLDOUT
from scripts.check_sallen_two_word import HOLDOUT as TWO_HOLDOUT
from scripts.verify_sallen_signed_receipt import verify

ROOT=Path(__file__).resolve().parents[1]
CLI=ROOT/"circuit2vult/circuit2vult.py"


class ScopeTests(unittest.TestCase):
    def test_exact_q_boundary_and_explicit_form_exclusions(self):
        for case in (STRATA[0],STRATA[3]):  # equality Q=1 and Q<1
            data=deck(case)
            with self.assertRaisesRegex(ValueError,"exact high-Q"):
                gate.two_word_scope(data,read_uploaded_netlist(data),form="direct")
        with TemporaryDirectory() as tmp:
            p,out=Path(tmp)/"in.cir",Path(tmp)/"out";p.write_bytes(deck(HOLDOUT[2]))
            with patch("circuit2vult.automatic.compare_filter") as measure:
                for opts in ({"sallen_two_word":"auto"},{"sallen_two_word":"direct","signed_sallen_key":True},
                             {"sallen_two_word":"direct","mna_audit":True},{"sallen_two_word":"signed","wdf":True}):
                    with self.subTest(opts=opts),self.assertRaises(ValueError):
                        convert(p,out,**opts)
                measure.assert_not_called()
            self.assertFalse(out.exists())

    def test_original_failure_blocks_candidate_and_no_fallback(self):
        with TemporaryDirectory() as tmp:
            p,out=Path(tmp)/"in.cir",Path(tmp)/"out";p.write_bytes(deck(HOLDOUT[2]))
            with patch("circuit2vult.automatic.compare_filter",return_value=SimpleNamespace(passou=False,teste="ac",detalhes={})), \
                 patch.object(gate,"two_word_candidate") as candidate,patch.object(gate,"signed_candidate") as signed:
                self.assertEqual(convert(p,out,sallen_two_word="direct")["status"],"failed")
                candidate.assert_not_called();signed.assert_not_called()
            with patch("circuit2vult.automatic.compare_filter",return_value=SimpleNamespace(passou=True,teste="ac",detalhes={})), \
                 patch.object(gate,"two_word_candidate",return_value=("unused",{"candidate_passed":False,"form":"direct"})) as candidate, \
                 patch.object(gate,"signed_candidate") as signed:
                result=convert(p,out,sallen_two_word="direct")
                self.assertEqual(result["status"],"failed");self.assertEqual(result["sallen_two_word"]["form"],"direct")
                candidate.assert_called_once();signed.assert_not_called()
            self.assertFalse(out.exists())

    def test_wrong_form_and_forged_source_never_publish(self):
        with TemporaryDirectory() as tmp:
            p,out=Path(tmp)/"in.cir",Path(tmp)/"out";p.write_bytes(deck(HOLDOUT[2]))
            for form,reason in (("signed","form receipt differs"),("direct","source form differs")):
                with patch("circuit2vult.automatic.compare_filter",return_value=SimpleNamespace(passou=True,teste="ac",detalhes={})), \
                     patch.object(gate,"two_word_candidate",return_value=("forged",{"candidate_passed":True,"form":form})):
                    r=convert(p,out,sallen_two_word="direct")
                    self.assertEqual(r["status"],"unverified")
                    self.assertIn(reason,r["sallen_two_word"]["reason"])
                self.assertFalse(out.exists())

    def test_stage_cannot_ignore_form(self):
        result=subprocess.run([sys.executable,str(CLI),str(ROOT/"examples/sallen_key.cir"),
                               "--sallen-two-word","direct","--stage","vultgen"],capture_output=True,text=True,timeout=15)
        self.assertNotEqual(result.returncode,0)
        self.assertIn("--sallen-two-word requires automatic conversion",result.stderr)


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class RealTests(unittest.TestCase):
    def test_explicit_two_forms_and_verifier(self):
        for case,form in ((HOLDOUT[2],"direct"),(HOLDOUT[4],"signed")):
            with self.subTest(case=case.name,form=form),TemporaryDirectory() as tmp:
                p,out=Path(tmp)/"in.cir",Path(tmp)/"out";p.write_bytes(deck(case))
                call=subprocess.run([sys.executable,str(CLI),str(p),"--sallen-two-word",form,"--out",str(out)],
                                    cwd=ROOT,text=True,capture_output=True,timeout=120)
                self.assertEqual(call.returncode,0,call.stdout+call.stderr)
                receipt=json.loads((out/"report.json").read_text())
                self.assertNotIn("sallen_precision",receipt)
                self.assertEqual(verify(out,p,two_word=form,remeasure=True)["remeasurement"],"passed")
                with self.assertRaises(ValueError):verify(out,p)
                with self.assertRaises(ValueError):verify(out,p,two_word="signed" if form=="direct" else "direct")
                receipt["sallen_two_word"]["comparison"]["form"]="signed" if form=="direct" else "direct"
                (out/"report.json").write_text(json.dumps(receipt))
                with self.assertRaisesRegex(ValueError,"form differs"):verify(out,p,two_word=form)

    def test_new_weak_damping_refuses_both_and_existing_signed_still_refuses(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"in.cir";p.write_bytes(deck(TWO_HOLDOUT[3]))
            for form in ("direct","signed"):
                out=Path(tmp)/form
                r=convert(p,out,sallen_two_word=form)
                self.assertEqual(r["status"],"failed")
                self.assertFalse(out.exists())
            p.write_bytes(deck(HOLDOUT[2]))
            out=Path(tmp)/"existing"
            self.assertEqual(convert(p,out,signed_sallen_key=True)["status"],"failed")
            self.assertFalse(out.exists())
