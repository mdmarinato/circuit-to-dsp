"""Compile and replay decision trace only, not real comparator qualification."""
import json
import shutil
from unittest import TestCase,skipUnless
from scripts.check_bmc069_scoped_edge_kernel import ROOT,measure
class BMC069ScopedEdgeKernelTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc069-scoped-edge-kernel-1114.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["frames_per_case"]),(12,12,2048))
        self.assertTrue(all(q["decision_mismatches"]==0 for q in r["rows"]))
        self.assertFalse(r["actual_TL074_comparator_dynamic_and_physical_jack_behavior_qualified"])
        self.assertFalse(r["plugin_or_whole_circuit_DSP_qualified"])
    @skipUnless(shutil.which("c++"),"C++ compiler unavailable")
    def test_compile_replay(self):
        recorded=json.loads((ROOT/"database/source-revision-audits/bmc069-scoped-edge-kernel-1114.json").read_text())
        actual=measure()
        self.assertEqual(actual["passes"],12)
        self.assertEqual([q["compiled_decision_sha256"]for q in actual["rows"]],[q["compiled_decision_sha256"]for q in recorded["rows"]])
