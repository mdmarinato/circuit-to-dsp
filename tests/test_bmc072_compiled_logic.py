"""Joint output possibilities preserve uncertainty and source master-gate semantics."""
import json
import shutil
from unittest import TestCase,skipUnless
from scripts.check_bmc072_compiled_logic import ROOT,measure
class BMC072CompiledLogicTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc072-compiled-logic-1143.json").read_text())
        self.assertEqual((r["total_cases"],r["matching_cases"],r["uncertain_output_tuple_cases"]),(486,486,310))
        self.assertTrue(all(q["compiled_sha256"]==q["reference_sha256"] and len(q["joint_output_masks"])==81 for q in r["rows"]))
        self.assertFalse(r["actual_analog_and_propagation_qualified"])
        self.assertFalse(r["Vult_plugin_or_whole_circuit_DSP_qualified"])
    @skipUnless(shutil.which("c++"),"C++ compiler unavailable")
    def test_compiled_replay(self):
        self.assertEqual(measure(),json.loads((ROOT/"database/source-revision-audits/bmc072-compiled-logic-1143.json").read_text()))
