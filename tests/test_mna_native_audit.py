"""Optional actual native host audit cannot be replaced by JS evidence."""

from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

import numpy as np

from scripts import check_mna_reduction as audit
from scripts import check_mna_native_render as native
from scripts import check_mna_example_corpus as corpus

ROOT = Path(__file__).resolve().parents[1]
RC = ROOT / "examples/rc_high_pass.cir"
RLC = ROOT / "examples/series_rlc.cir"
COMPILER = ROOT / "node_modules/.bin/vultc"


class NativeScopeTests(unittest.TestCase):
    def test_native_tool_missing_or_invalid_stimulus_blocks(self):
        with patch.object(native,"COMPILER",ROOT/"nonexistent-vult"):
            with self.assertRaisesRegex(ValueError,"requires"):
                native.render_native("",[1.,0.])
        with self.assertRaises(ValueError):
            native.render_native("",[float("inf")])

    def test_js_only_receipt_cannot_qualify_native_corpus(self):
        self.assertFalse(corpus.native_receipt_passed(
            {"probes":{"node:out":{"passed":True}},"product":{"passed":True}}))


@unittest.skipUnless(COMPILER.is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class CompiledNativeAuditTests(unittest.TestCase):
    def test_real_rc_native_probes_and_product(self):
        report=audit.run_native(RC.read_bytes())
        self.assertEqual(report["status"],"passed")
        self.assertTrue(corpus.native_receipt_passed(report))
        self.assertIn("native_product_delta_v",report["product"])
        for probe in [*report["probes"].values(), report["product"]]:
            self.assertEqual(len(probe["native_float32"]["generated_cpp_sha256"]),64)
            self.assertTrue(probe["native_float32"]["passed"])

    def test_native_current_mutation_cannot_be_hidden_by_js(self):
        original=audit.render_native
        original_reducer=audit.reduce_independent_storage
        target=original_reducer(audit.checked_rlc_model(RLC.read_bytes())[1],"l1",probe="inductor").source()
        def mutated(source,stimulus):
            audio,identity=original(source,stimulus)
            return (audio*0,identity) if source==target else (audio,identity)
        with patch.object(audit,"render_native",side_effect=mutated):
            report=audit.run_native(RLC.read_bytes(),rlc=True)
        self.assertEqual(report["status"],"failed")
        self.assertFalse(report["probes"]["inductor:l1"]["native_float32"]["passed"])
        self.assertLess(report["probes"]["inductor:l1"]["peak_abs_error_a_per_v"],2e-10)
        self.assertTrue(report["probes"]["node:out"]["native_float32"]["passed"])

    def test_native_product_mutation_fails_without_relaxing_js_gate(self):
        original=audit.render_native
        def mutated(source,stimulus):
            audio,identity=original(source,stimulus)
            if "Experimental" not in source:
                audio=audio.copy()
                audio[0]+=3e-7
            return audio,identity
        with patch.object(audit,"render_native",side_effect=mutated):
            report=audit.run_native(RC.read_bytes())
        self.assertEqual(report["status"],"failed")
        self.assertTrue(all(p["passed"] for p in report["probes"].values()))
        self.assertGreater(report["product"]["native_product_delta_v"],1e-7)
        self.assertFalse(report["product"]["passed"])

    def test_default_js_audit_does_not_invoke_native_compiler(self):
        with patch.object(audit,"render_native",side_effect=AssertionError("not requested")) as check:
            report=audit.run(RC.read_bytes())
        check.assert_not_called()
        self.assertEqual(report["status"],"passed")
        self.assertNotIn("native_float32_limits",report)
