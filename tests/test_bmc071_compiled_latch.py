"""Require all compiled possible-state traces to preserve unknown and forbidden states."""
import json
import shutil
from unittest import TestCase,skipUnless
from scripts.check_bmc071_compiled_latch import ROOT,measure
class BMC071CompiledLatchTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc071-compiled-latch-1133.json").read_text())
        self.assertEqual((r["matching_trace_groups"],r["total_decisions"]),(4,598016))
        self.assertTrue(all(q["matches"]and q["unknown_count"]>0 and q["forbidden_count"]>0 for q in r["rows"]))
        self.assertFalse(r["actual_powerup_release_order_timing_qualified"])
        self.assertFalse(r["Vult_plugin_or_whole_circuit_DSP_qualified"])
    @skipUnless(shutil.which("c++"),"C++ compiler unavailable")
    def test_compiled_replay(self):
        recorded=json.loads((ROOT/"database/source-revision-audits/bmc071-compiled-latch-1133.json").read_text())
        self.assertEqual(measure(),recorded)
